from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    APP_NAME: str = "JobAutoApply"
    DEBUG: bool = True
    SECRET_KEY: str = "dev-secret-key-change-in-production-use-256bit-random"

    DATABASE_URL: str = "sqlite+aiosqlite:///./job_apply.db"
    REDIS_URL: str = "redis://localhost:6379/0"

    GROQ_API_KEY: str = ""
    LANGCHAIN_API_KEY: str = ""
    LANGCHAIN_TRACING_V2: bool = False
    LANGCHAIN_PROJECT: str = "job-auto-apply-local"

    CHROMA_PERSIST_DIR: str = "./chroma_db"
    UPLOAD_DIR: str = "./uploads"
    MAX_FILE_SIZE_MB: int = 10

    DAILY_APPLY_LIMIT: int = 50
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440

    # Job portal credentials
    NAUKRI_COOKIE: str = ""
    NAUKRI_EMAIL: str = ""
    NAUKRI_PASSWORD: str = ""

    class Config:
        env_file = ".env"
        extra = "ignore"


@lru_cache
def get_settings() -> Settings:
    return Settings()
