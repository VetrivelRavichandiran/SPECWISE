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
    # Gemini is used when GEMINI_API_KEY is set, otherwise OpenAI-compatible.
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-3.5-flash"
    # Tried in order when the configured model is not available for the key.
    GEMINI_FALLBACK_MODELS: str = "gemini-2.5-flash,gemini-2.5-flash-lite"
    GEMINI_BASE_URL: str = "https://generativelanguage.googleapis.com/v1beta"

    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-4o-mini"
    OPENAI_BASE_URL: str = "https://api.openai.com/v1"
    AI_TIMEOUT_SECONDS: float = 60.0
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

    @property
    def ai_provider(self) -> str:
        """Which model provider to use: gemini, openai, or none."""
        if self.GEMINI_API_KEY.strip():
            return "gemini"
        if self.OPENAI_API_KEY.strip():
            return "openai"
        return "none"

    @property
    def gemini_model_list(self) -> list:
        models = [self.GEMINI_MODEL.strip()]
        models += [m.strip() for m in self.GEMINI_FALLBACK_MODELS.split(",") if m.strip()]
        return [m for m in dict.fromkeys(models) if m]


@lru_cache()
def get_settings() -> Settings:
    settings = Settings()
    settings.AI_ENABLED = settings.ai_provider != "none"
    return settings


settings = get_settings()
