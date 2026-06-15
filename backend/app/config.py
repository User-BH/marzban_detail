from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment / .env file."""

    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    # --- General ---
    app_name: str = "Marzban Detail Panel"
    environment: Literal["development", "production"] = "development"
    debug: bool = True
    api_prefix: str = "/api"

    # --- Security ---
    # Used for session cookies and JWT signing. MUST be overridden in production.
    secret_key: str = "change-me-in-production-please-32-chars-min"
    # Fernet key used to encrypt secrets at rest (tokens, bot tokens).
    # If not provided, derived deterministically from secret_key.
    encryption_key: str | None = None
    session_cookie_name: str = "mdp_session"
    session_max_age_seconds: int = 60 * 60 * 12  # 12h
    cookie_secure: bool = False  # set True behind HTTPS in production
    cookie_samesite: Literal["lax", "strict", "none"] = "lax"

    # Bootstrap panel admin (created on first run if no admins exist).
    bootstrap_admin_username: str = "admin"
    bootstrap_admin_password: str = "admin"

    # --- Database ---
    # Examples:
    #   sqlite+aiosqlite:///./data/panel.db
    #   postgresql+asyncpg://user:pass@host:5432/dbname
    database_url: str = "sqlite+aiosqlite:///./data/panel.db"

    # --- Mock mode ---
    # When true, the panel does not talk to a real Marzban/Xray and serves
    # generated demo data so the UI and workers can be exercised offline.
    mock_mode: bool = False

    # --- Marzban connection (optional bootstrap; can also be set via UI) ---
    marzban_base_url: str | None = None
    marzban_username: str | None = None
    marzban_password: str | None = None
    marzban_verify_ssl: bool = True

    # --- Refresh / worker intervals (seconds) ---
    overview_refresh_seconds: int = 3
    online_refresh_seconds: int = 8
    ip_limit_window_seconds: int = 120
    ip_limit_tick_seconds: int = 10

    # --- CORS (frontend origin) ---
    cors_origins: str = "http://localhost:3000"

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
