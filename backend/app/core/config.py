from __future__ import annotations

from functools import lru_cache
from typing import List

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    APP_ENV: str = "development"
    APP_VERSION: str = "1.0.0"
    LOG_LEVEL: str = "INFO"
    ALLOWED_ORIGINS: str = "http://localhost:5173"

    DATABASE_URL: str = "sqlite:///./dev.db"
    SUPABASE_URL: str = "https://example.supabase.co"
    SUPABASE_SERVICE_ROLE_KEY: str = ""
    SUPABASE_JWT_ISSUER: str = ""
    SUPABASE_JWKS_URL: str = ""
    SUPABASE_JWT_SECRET: str = ""
    SUPABASE_STORAGE_BUCKET: str = "resumes"

    LOCAL_DEV_AUTH: bool = False
    LOCAL_DEV_JWT_SECRET: str = "local-dev-secret-change-me-32chars"
    LOCAL_STORAGE_DIR: str = "./local_storage"

    AI_PROVIDER_CHAIN_EXTRACTION: str = "groq_small,gemini_flash"
    AI_PROVIDER_CHAIN_JD: str = "groq_small,gemini_flash"
    AI_PROVIDER_CHAIN_PLAN: str = "gemini_flash,groq_large"
    AI_PROVIDER_CHAIN_TURN: str = "gemini_flash,groq_large"
    AI_PROVIDER_CHAIN_REPORT: str = "gemini_flash,groq_large"

    GEMINI_API_KEY: str = ""
    GROQ_API_KEY: str = ""
    OPENROUTER_API_KEY: str = ""
    ANTHROPIC_API_KEY: str = ""
    OLLAMA_BASE_URL: str = ""
    AI_FAKE_PROVIDER: bool = False

    MAX_UPLOAD_MB: int = 5
    MAX_PDF_PAGES: int = 10
    RESUME_RETENTION_DAYS: int = 90
    RAW_TEXT_RETENTION_DAYS: int = 30
    DEFAULT_INTERVIEW_TOKEN_BUDGET: int = 60000
    COMPANY_MONTHLY_TOKEN_BUDGET: int = 300000
    GLOBAL_DAILY_TOKEN_CAP: int = 400000
    RATE_LIMIT_DEFAULT: str = "60/minute"
    PORTAL_BASE_URL: str = "http://localhost:5173"

    @field_validator("LOCAL_DEV_AUTH")
    @classmethod
    def forbid_dev_auth_in_prod(cls, v: bool, info) -> bool:
        if v and info.data.get("APP_ENV") == "production":
            raise ValueError("LOCAL_DEV_AUTH cannot be enabled in production")
        return v

    @property
    def allowed_origins_list(self) -> List[str]:
        return [o.strip().rstrip("/") for o in self.ALLOWED_ORIGINS.split(",") if o.strip()]

    def provider_chain(self, task: str) -> List[str]:
        mapping = {
            "extraction": self.AI_PROVIDER_CHAIN_EXTRACTION,
            "jd": self.AI_PROVIDER_CHAIN_JD,
            "plan": self.AI_PROVIDER_CHAIN_PLAN,
            "turn": self.AI_PROVIDER_CHAIN_TURN,
            "report": self.AI_PROVIDER_CHAIN_REPORT,
        }
        raw = mapping.get(task, self.AI_PROVIDER_CHAIN_TURN)
        return [p.strip() for p in raw.split(",") if p.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
