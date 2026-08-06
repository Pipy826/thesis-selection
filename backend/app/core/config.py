from __future__ import annotations

import os
import secrets
from dataclasses import dataclass
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parents[3]
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)


@dataclass(frozen=True)
class Settings:
    app_name: str = "Thesis Selection Platform"
    database_url: str = os.getenv("DATABASE_URL", f"sqlite:///{(DATA_DIR / 'thesis_selection_v2.db').as_posix()}")
    reservation_minutes: int = int(os.getenv("RESERVATION_MINUTES", "5"))
    cookie_secure: bool = os.getenv("COOKIE_SECURE", "0") == "1"
    auth_secret: str = os.getenv("AUTH_SECRET") or secrets.token_urlsafe(32)
    token_expire_minutes: int = int(os.getenv("TOKEN_EXPIRE_MINUTES", "480"))


settings = Settings()
