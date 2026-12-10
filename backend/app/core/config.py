from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_BACKEND_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(str(_BACKEND_DIR / ".env"), ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "Fixora"
    APP_ENV: str = "local"
    APP_DEBUG: bool = True
    API_V1_PREFIX: str = "/api/v1"

    # Database (PostgreSQL in production/docker; SQLite URL supported for local dev/testing)
    DATABASE_URL: str = "postgresql+psycopg://fixora:fixora@localhost:5432/fixora"

    # Security / JWT
    SECRET_KEY: str = "change-me-in-production-use-a-long-random-string"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 24 hours
    # Temporary: skip login and treat anonymous requests as the first admin (or any user).
    AUTH_DISABLED: bool = False

    # CORS
    CORS_ORIGINS: str = "http://localhost:5173,http://localhost:3000,http://127.0.0.1:5173"

    # AI Configuration
    AI_PROVIDER: str = "gemini"  # gemini | openai | mock
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-3.8-flash"
    GEMINI_FAST_MODEL: str = ""
    GEMINI_ADVANCED_MODEL: str = ""
    AI_REQUEST_TIMEOUT: int = 25  # seconds
    AI_STREAM_MAX_TOKENS: int = 1200
    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-4o"
    OPENAI_REQUEST_TIMEOUT: int = 90
    OPENAI_ANALYTICS_TIMEOUT: int = 120

    # Chat & Token Optimization
    CHAT_MAX_TOKENS: int = 4000
    CHAT_TEMPERATURE: float = 0.7
    CHAT_MAX_CONTEXT_TOKENS: int = 8000
    CHAT_FEEDBACK_SAMPLE_SIZE: int = 50
    CHAT_FEEDBACK_CACHE_DURATION: int = 3600

    # Redis / Celery (optional for background workers)
    REDIS_URL: str = "redis://localhost:6379/0"
    CELERY_BROKER_URL: str = "redis://localhost:6379/0"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/0"

    # File storage
    UPLOAD_DIR: str = "uploads"
    UPLOAD_BASE_URL: str = "/uploads"
    MAX_IMAGE_UPLOAD_BYTES: int = 5 * 1024 * 1024  # 5 MB

    # Geocoding (configurable provider; defaults to OpenStreetMap Nominatim)
    GEOCODING_PROVIDER: str = "nominatim"
    NOMINATIM_BASE_URL: str = "https://nominatim.openstreetmap.org"
    GEOCODING_USER_AGENT: str = "FixoraCivicPlatform/1.0"

    @field_validator("DATABASE_URL")
    @classmethod
    def normalize_database_url(cls, value: str) -> str:
        url = (value or "").strip()
        if not url:
            raise ValueError("DATABASE_URL must be configured in backend/.env")
        if url.startswith("psql "):
            raise ValueError(
                "DATABASE_URL appears to be a psql CLI command. "
                "Please use a PostgreSQL connection URI: postgresql+psycopg://USER:PASSWORD@HOST:PORT/DBNAME?sslmode=require"
            )
        if url.startswith("postgres://"):
            return "postgresql+psycopg://" + url[len("postgres://"):]
        if url.startswith("postgresql://"):
            return "postgresql+psycopg://" + url[len("postgresql://"):]
        return url

    @model_validator(mode="after")
    def validate_production_security(self) -> "Settings":
        env = (self.APP_ENV or "").strip().lower()
        if env not in {"local", "dev", "development", "test", "testing"}:
            if self.AUTH_DISABLED:
                raise ValueError("AUTH_DISABLED cannot be enabled in non-local environments.")
            secret = (self.SECRET_KEY or "").strip()
            if secret in {"", "change-me-in-production-use-a-long-random-string", "secret", "changeme"} or len(secret) < 32:
                raise ValueError(
                    "SECRET_KEY must be set to a strong non-default value (at least 32 characters) in non-local environments."
                )
        return self

    @property
    def cors_origins_list(self) -> List[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()

