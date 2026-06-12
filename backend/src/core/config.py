"""
Radar Reputacional — Core Configuration

Centralizes all environment settings using pydantic-settings.
"""

from functools import lru_cache

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ── Application ───────────────────────────────────
    app_name: str = "Radar Reputacional"
    app_version: str = "0.1.0"
    environment: str = "development"
    debug: bool = True

    # ── Database ──────────────────────────────────────
    database_url: str = "postgresql+asyncpg://radar:radar_secret_2026@localhost:5432/radar_reputacional"

    # ── Redis ─────────────────────────────────────────
    redis_url: str = "redis://localhost:6379/0"

    # ── Meilisearch ───────────────────────────────────
    meilisearch_url: str = "http://localhost:7700"
    meilisearch_key: str = "radar_meili_master_key_2026"

    # ── JWT ───────────────────────────────────────────
    jwt_secret: str = "radar-reputacional-super-secret-key-change-in-production"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 1440  # 24 hours
    auth_cookie_name: str = "tdo_token"
    csrf_cookie_name: str = "tdo_csrf"
    cookie_samesite: str = "lax"
    cookie_secure: bool = False
    frontend_url: str = "http://localhost:3000"
    password_reset_expire_minutes: int = 60
    auth_rate_limit_attempts: int = 10
    auth_rate_limit_window_seconds: int = 60
    coleta_interval_minutes: int = 60
    coleta_max_articles_per_run: int = 80
    crise_spike_min_negativas: int = 5
    crise_spike_factor: float = 2.0
    alerta_webhook_url: str = ""
    telegram_bot_token: str = ""
    telegram_chat_id: str = ""

    # ── Security / Feature flags ──────────────────────
    allow_public_registration: bool = True
    public_stats_rate_limit: int = 30
    public_stats_window_seconds: int = 60

    # ── News APIs ─────────────────────────────────────
    news_api_key: str = ""
    gnews_api_key: str = ""

    # ── Social APIs ───────────────────────────────────
    youtube_api_key: str = ""
    twitter_bearer_token: str = ""
    instagram_access_token: str = ""
    instagram_business_account_id: str = ""

    # ── Portal da Transparência (CGU) ────────────────
    portal_transparencia_token: str = ""

    # ── Email (recuperação de senha) ──────────────────
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_from_email: str = "noreply@todeolho.local"
    smtp_use_tls: bool = True

    # ── Meilisearch backfill ──────────────────────────
    meilisearch_backfill_on_startup: bool = False

    # ── CORS ──────────────────────────────────────────
    cors_origins: str = "http://localhost:3000"

    # ── Bootstrap (primeiro deploy) ─────────────────
    bootstrap_admin_email: str = ""
    bootstrap_admin_password: str = ""

    @property
    def cors_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",")]

    @property
    def is_production(self) -> bool:
        return self.environment.lower() == "production"

    @property
    def cookie_settings(self) -> dict:
        samesite = self.cookie_samesite.lower()
        if samesite not in ("lax", "strict", "none"):
            samesite = "lax"
        secure = self.cookie_secure or (samesite == "none")
        return {"samesite": samesite, "secure": secure}

    @model_validator(mode="after")
    def normalize_database_url(self):
        if self.database_url.startswith("postgresql://"):
            self.database_url = self.database_url.replace(
                "postgresql://", "postgresql+asyncpg://", 1
            )
        elif self.database_url.startswith("postgres://"):
            self.database_url = self.database_url.replace(
                "postgres://", "postgresql+asyncpg://", 1
            )
        return self

    @model_validator(mode="after")
    def validate_security_settings(self):
        if self.is_production:
            if len(self.jwt_secret) < 32:
                raise ValueError("JWT_SECRET deve ter pelo menos 32 caracteres em produção")
            if "change-in-production" in self.jwt_secret.lower():
                raise ValueError("JWT_SECRET padrão não pode ser usado em produção")
            if "change_this" in self.jwt_secret.lower():
                raise ValueError("JWT_SECRET placeholder não pode ser usado em produção")
            if self.debug:
                raise ValueError("DEBUG deve ser false em produção")
            if self.allow_public_registration:
                raise ValueError("ALLOW_PUBLIC_REGISTRATION deve ser false em produção")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
