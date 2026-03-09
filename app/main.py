import os
import datetime
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Depends, Form, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from sqlalchemy import func, cast, Date

from app.database import engine, get_db, Base
from app.models import Settings, ClickEvent, Visit
from app.auth import (
    verify_credentials,
    create_session_token,
    validate_session_token,
    hash_ip,
    SESSION_COOKIE,
)


# ---------------------------------------------------------------------------
# Lifespan: create tables on startup
# ---------------------------------------------------------------------------
@asynccontextmanager
async def lifespan(application: FastAPI):
    Base.metadata.create_all(bind=engine)
    # Seed default settings if the table is empty
    db = next(get_db())
    if db.query(Settings).first() is None:
        db.add(Settings(id=1))
        db.commit()
    db.close()
    yield


app = FastAPI(title="Techshop Smart Sticker", lifespan=lifespan)

# Static files & templates
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
app.mount("/static", StaticFiles(directory=os.path.join(BASE_DIR, "static")), name="static")
templates = Jinja2Templates(directory=os.path.join(BASE_DIR, "templates"))


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _require_admin(request: Request):
    """Raise 403 if the request has no valid session cookie."""
    token = request.cookies.get(SESSION_COOKIE)
    if not token or not validate_session_token(token):
        raise HTTPException(status_code=303, headers={"Location": "/admin/login"})


def _get_settings(db: Session) -> Settings:
    s = db.query(Settings).first()
    if s is None:
        s = Settings(id=1)
        db.add(s)
        db.commit()
        db.refresh(s)
    return s


# ---------------------------------------------------------------------------
# Landing page
# ---------------------------------------------------------------------------
@app.get("/", response_class=HTMLResponse)
def landing(request: Request, db: Session = Depends(get_db)):
    settings = _get_settings(db)

    # Record visit
    ip = request.client.host if request.client else "unknown"
    db.add(Visit(ip_hash=hash_ip(ip), user_agent=str(request.headers.get("user-agent", ""))))
    db.commit()

    return templates.TemplateResponse("landing.html", {
        "request": request,
        "settings": settings,
    })


# ---------------------------------------------------------------------------
# Click tracking → redirect
# ---------------------------------------------------------------------------
@app.get("/click/{button}")
def click(button: str, request: Request, db: Session = Depends(get_db)):
    if button not in ("review", "telegram"):
        raise HTTPException(status_code=404, detail="Unknown button")

    settings = _get_settings(db)

    ip = request.client.host if request.client else "unknown"
    db.add(ClickEvent(
        button_type=button,
        ip_hash=hash_ip(ip),
        user_agent=str(request.headers.get("user-agent", "")),
    ))
    db.commit()

    target_url = settings.review_url if button == "review" else settings.telegram_url
    return RedirectResponse(url=target_url, status_code=302)


# ---------------------------------------------------------------------------
# Admin — login
# ---------------------------------------------------------------------------
@app.get("/admin/login", response_class=HTMLResponse)
def admin_login_page(request: Request):
    return templates.TemplateResponse("login.html", {"request": request, "error": None})


@app.post("/admin/login", response_class=HTMLResponse)
def admin_login(request: Request, username: str = Form(...), password: str = Form(...)):
    if not verify_credentials(username, password):
        return templates.TemplateResponse("login.html", {
            "request": request,
            "error": "Неверный логин или пароль",
        })
    response = RedirectResponse(url="/admin", status_code=302)
    response.set_cookie(SESSION_COOKIE, create_session_token(), httponly=True, samesite="lax")
    return response


# ---------------------------------------------------------------------------
# Admin — dashboard
# ---------------------------------------------------------------------------
@app.get("/admin", response_class=HTMLResponse)
def admin_dashboard(request: Request, db: Session = Depends(get_db), period: str = "7"):
    _require_admin(request)
    settings = _get_settings(db)

    # Determine date filter
    now = datetime.datetime.utcnow()
    if period == "today":
        since = now.replace(hour=0, minute=0, second=0, microsecond=0)
    elif period == "30":
        since = now - datetime.timedelta(days=30)
    elif period == "all":
        since = datetime.datetime(2000, 1, 1)
    else:
        period = "7"
        since = now - datetime.timedelta(days=7)

    # Aggregate stats
    total_visits = db.query(func.count(Visit.id)).filter(Visit.created_at >= since).scalar() or 0
    review_clicks = db.query(func.count(ClickEvent.id)).filter(
        ClickEvent.button_type == "review", ClickEvent.created_at >= since
    ).scalar() or 0
    telegram_clicks = db.query(func.count(ClickEvent.id)).filter(
        ClickEvent.button_type == "telegram", ClickEvent.created_at >= since
    ).scalar() or 0

    # Daily clicks for chart
    daily_rows = (
        db.query(
            cast(ClickEvent.created_at, Date).label("day"),
            ClickEvent.button_type,
            func.count(ClickEvent.id).label("cnt"),
        )
        .filter(ClickEvent.created_at >= since)
        .group_by("day", ClickEvent.button_type)
        .order_by("day")
        .all()
    )

    chart_data = {}
    for row in daily_rows:
        day_str = str(row.day)
        if day_str not in chart_data:
            chart_data[day_str] = {"review": 0, "telegram": 0}
        chart_data[day_str][row.button_type] = row.cnt

    return templates.TemplateResponse("admin.html", {
        "request": request,
        "settings": settings,
        "total_visits": total_visits,
        "review_clicks": review_clicks,
        "telegram_clicks": telegram_clicks,
        "chart_data": chart_data,
        "period": period,
    })


# ---------------------------------------------------------------------------
# Admin — save settings
# ---------------------------------------------------------------------------
@app.post("/admin/settings")
def admin_save_settings(
    request: Request,
    db: Session = Depends(get_db),
    review_url: str = Form(""),
    telegram_url: str = Form(""),
    review_button_text: str = Form(""),
    telegram_button_text: str = Form(""),
    review_button_enabled: str = Form("off"),
    telegram_button_enabled: str = Form("off"),
):
    _require_admin(request)
    settings = _get_settings(db)
    settings.review_url = review_url.strip()
    settings.telegram_url = telegram_url.strip()
    settings.review_button_text = review_button_text.strip() or "⭐ Оставить отзыв"
    settings.telegram_button_text = telegram_button_text.strip() or "🎁 Получить скидку"
    settings.review_button_enabled = review_button_enabled == "on"
    settings.telegram_button_enabled = telegram_button_enabled == "on"
    db.commit()
    return RedirectResponse(url="/admin", status_code=302)


# ---------------------------------------------------------------------------
# Admin — logout
# ---------------------------------------------------------------------------
@app.get("/admin/logout")
def admin_logout():
    response = RedirectResponse(url="/admin/login", status_code=302)
    response.delete_cookie(SESSION_COOKIE)
    return response
