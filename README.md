# Techshop — Умная наклейка-визитка

Веб-приложение для QR-наклейки: клиент сканирует код и видит кнопки «Оставить отзыв» и «Получить скидку».

## Стек

- **Backend**: Python / FastAPI
- **Database**: PostgreSQL (Railway) / SQLite (local dev)
- **Frontend**: Jinja2 + Vanilla CSS
- **Deploy**: Railway (Nixpacks)

## Локальная разработка

```bash
python -m venv venv
venv\Scripts\activate        # Windows
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Перейти на [http://localhost:8000](http://localhost:8000)

Админка: [http://localhost:8000/admin/login](http://localhost:8000/admin/login)
- Логин: `admin`
- Пароль: `TechShop2026!`

## Переменные окружения (Railway)

| Переменная | Значение |
|---|---|
| `DATABASE_URL` | авто от Railway PostgreSQL |
| `SECRET_KEY` | случайная строка (для подписи cookies) |
| `ADMIN_USER` | `admin` |
| `ADMIN_PASSWORD` | `TechShop2026!` |

## Генерация наклейки

```bash
python sticker/generate_sticker.py https://your-app.up.railway.app
```

Создаст `sticker/sticker_58x40.svg` — готовый к печати на Xprinter 365B.
