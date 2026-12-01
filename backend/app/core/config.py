from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field, field_validator

class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

    APP_NAME: str = "Internal Company AI Knowledge Assistant"
    APP_ENV: str = "development"
    DEBUG: bool = False
    API_V1_PREFIX: str = "/api/v1"

    # Database
    DATABASE_URL: str = "sqlite:///./app_local.db"
    # To use PostgreSQL: "postgresql+psycopg://postgres:postgres@localhost:5432/company_assistant"

    # Security & Auth
    SECRET_KEY: str = "dev-insecure-secret-key-change-in-production-min-32-chars-long"
    SESSION_COOKIE_NAME: str = "company_ai_session"
    SESSION_MAX_AGE_SECONDS: int = 60 * 60 * 8  # 8 hours
    COOKIE_SECURE: bool = False  # Set to True in production HTTPS
    COOKIE_SAMESITE: str = "lax"

    # CORS
    ALLOWED_ORIGINS: List[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000"
    ]

    # File uploads
    STORAGE_DIR: str = "./storage/documents"
    MAX_UPLOAD_SIZE_MB: int = 25

    # AI & Retrieval
    AI_PROVIDER: str = "mock"  # "mock", "gemini", "openai"
    AI_API_KEY: str = ""
    CHAT_MODEL: str = "mock-model"
    EMBEDDING_MODEL: str = "mock-embeddings"
    EMBEDDING_DIMENSION: int = 384
    AI_TIMEOUT_SECONDS: int = 20
    AI_MAX_RETRIES: int = 2

    # Gemini settings (used when AI_PROVIDER=gemini)
    GEMINI_API_KEY: str = ""
    GEMINI_CHAT_MODEL: str = "gemini-4-hydrogen"
    GEMINI_EMBEDDING_MODEL: str = "gemini-embedding-001"

    # OpenAI-compatible settings (used when AI_PROVIDER=openai)
    OPENAI_API_KEY: str = ""
    OPENAI_BASE_URL: str = "https://api.openai.com/v1"
    OPENAI_CHAT_MODEL: str = "gpt-4o-mini"
    OPENAI_EMBEDDING_MODEL: str = "text-embedding-3-small"

    # Review policies
    REQUIRE_INDEPENDENT_APPROVAL: bool = True

    @field_validator("DATABASE_URL", mode="before")
    @classmethod
    def normalize_database_url(cls, value: str) -> str:
        if isinstance(value, str):
            if value.startswith("postgres://"):
                return value.replace("postgres://", "postgresql+psycopg://", 1)
            if value.startswith("postgresql://"):
                return value.replace("postgresql://", "postgresql+psycopg://", 1)
        return value

settings = Settings()
