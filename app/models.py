import datetime
from sqlalchemy import Column, Integer, String, Boolean, DateTime, Text
from app.database import Base


class Settings(Base):
    """Singleton row: stores all configurable settings."""
    __tablename__ = "settings"

    id = Column(Integer, primary_key=True, default=1)
    review_url = Column(Text, default="https://g.page/review")
    telegram_url = Column(Text, default="https://t.me/techshop")
    review_button_text = Column(String(120), default="⭐ Оставить отзыв")
    telegram_button_text = Column(String(120), default="🎁 Получить скидку")
    review_button_enabled = Column(Boolean, default=True)
    telegram_button_enabled = Column(Boolean, default=True)


class ClickEvent(Base):
    """Tracks every button click."""
    __tablename__ = "click_events"

    id = Column(Integer, primary_key=True, autoincrement=True)
    button_type = Column(String(20), nullable=False)  # 'review' or 'telegram'
    ip_hash = Column(String(64), nullable=True)
    user_agent = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)


class Visit(Base):
    """Tracks every landing page visit."""
    __tablename__ = "visits"

    id = Column(Integer, primary_key=True, autoincrement=True)
    ip_hash = Column(String(64), nullable=True)
    user_agent = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
