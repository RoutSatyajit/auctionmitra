"""Application configuration using Pydantic Settings."""

from functools import lru_cache
from typing import List

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Database
    POSTGRES_DB: str = "auctionmitra"
    POSTGRES_USER: str = "auctionmitra"
    POSTGRES_PASSWORD: str = "auctionmitra"
    DATABASE_URL: str = Field(
        default="postgresql+asyncpg://auctionmitra:auctionmitra@localhost:5432/auctionmitra",
        validation_alias="DATABASE_URL",
    )

    # Supabase Auth
    SUPABASE_URL: str = ""
    SUPABASE_ANON_KEY: str = ""
    SUPABASE_SERVICE_ROLE_KEY: str = ""

    # JWT
    SECRET_KEY: str = "dev-secret-key-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    # Application
    ENVIRONMENT: str = "development"
    LOG_LEVEL: str = "INFO"

    # Scrapers
    SCRAPER_USER_AGENT: str = "AuctionMitra/1.0 (+https://auctionmitra.example.com; contact@auctionmitra.example.com)"
    SCRAPER_RATE_LIMIT_SECONDS: float = 2.0
    SCRAPER_TIMEOUT_SECONDS: int = 30

    # Maps
    LEAFLET_TILE_URL: str = "https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"

    # Push Notifications (Firebase)
    FIREBASE_PROJECT_ID: str = ""
    FIREBASE_PRIVATE_KEY: str = ""
    FIREBASE_CLIENT_EMAIL: str = ""

    # Telegram Bot
    TELEGRAM_BOT_TOKEN: str = ""

    # Email (Brevo)
    BREVO_API_KEY: str = ""
    BREVO_SENDER_EMAIL: str = "noreply@auctionmitra.example.com"

    # Sentry
    SENTRY_DSN: str = ""

    # CORS
    FRONTEND_URL: str = "http://localhost:3000"
    MOBILE_APP_URL: str = "exp://localhost:8081"

    @property
    def cors_origins(self) -> List[str]:
        """Get CORS allowed origins."""
        origins = [self.FRONTEND_URL, self.MOBILE_APP_URL]
        if self.ENVIRONMENT == "development":
            origins.extend([
                "http://localhost:3000",
                "http://localhost:5173",
                "http://127.0.0.1:3000",
                "http://127.0.0.1:5173",
                "exp://localhost:8081",
                "exp://127.0.0.1:8081",
            ])
        return list(set(origins))

    @property
    def is_production(self) -> bool:
        """Check if running in production."""
        return self.ENVIRONMENT.lower() == "production"


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()