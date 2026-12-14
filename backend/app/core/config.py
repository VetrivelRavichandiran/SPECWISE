"""SPECWISE Backend Configuration"""
from pydantic_settings import BaseSettings, SettingsConfigDict
from functools import lru_cache


class Settings(BaseSettings):
    # Unknown keys in .env are ignored so extra deployment variables never break startup.
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    APP_NAME: str = "SPECWISE"
    APP_VERSION: str = "1.1.0"
    ENVIRONMENT: str = "development"
    SECRET_KEY: str = "dev-secret-key-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 1 week

    # Database
    DATABASE_URL: str = "sqlite:///./specwise.db"

    # File uploads
    MAX_FILE_SIZE: int = 10 * 1024 * 1024  # 10MB
    ALLOWED_EXTENSIONS: str = "pdf,docx,txt,md,markdown"
    UPLOAD_DIR: str = "./uploads"

    # AI Configuration (optional; the app works without a key)
    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-4o-mini"
    OPENAI_BASE_URL: str = "https://api.openai.com/v1"
    AI_TIMEOUT_SECONDS: float = 45.0
    AI_MAX_RETRIES: int = 1
    AI_ENABLED: bool = False  # Auto-set based on API key presence

    # CORS
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"
    # Optional extra origin (for example the deployed frontend).
    FRONTEND_URL: str = ""

    @property
    def allowed_extensions_set(self) -> set:
        return {v.strip() for v in self.ALLOWED_EXTENSIONS.split(",") if v.strip()}

    @property
    def cors_origins_list(self) -> list:
        origins = [v.strip() for v in self.CORS_ORIGINS.split(",") if v.strip()]
        if self.FRONTEND_URL:
            origins.append(self.FRONTEND_URL.strip())
        return list(dict.fromkeys(origins))


@lru_cache()
def get_settings() -> Settings:
    settings = Settings()
    settings.AI_ENABLED = bool(settings.OPENAI_API_KEY)
    return settings


settings = get_settings()
