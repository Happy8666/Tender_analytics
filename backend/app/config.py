# backend/app/config.py
from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    # Database
    DATABASE_URL: str = "postgresql+asyncpg://user:pass@localhost:5432/contractors"
    REDIS_URL: str = "redis://localhost:6379/0"

    # LLM
    OPENAI_API_KEY: Optional[str] = None
    OPENROUTER_API_KEY: Optional[str] = None
    ANTHROPIC_API_KEY: Optional[str] = None
    LLM_PROVIDER: str = "openai"  # openai, openrouter, anthropic, local
    LLM_MODEL: str = "gpt-4o"
    LOCAL_LLM_URL: str = "http://localhost:11434"  # Ollama
    GIGACHAT_CREDENTIALS: Optional[str] = None
    GIGACHAT_MODEL: str = "GigaChat"
    GIGACHAT_VERIFY_SSL: bool = False
    GIGACHAT_SCOPE: str = "GIGACHAT_API_PERS"

    # Search APIs
    SERPER_API_KEY: str = ""  # Google Search API
    TAVILY_API_KEY: str = ""  # AI-powered search

    # Russian Data Sources
    DADATA_API_KEY: str = ""  # ДаДата — данные о компаниях
    DADATA_SECRET: str = ""
    RUSPROFILE_API_KEY: str = ""
    ZACHESTNYIBIZNES_KEY: str = ""

    # Vector DB
    QDRANT_URL: str = "http://localhost:6333"
    EMBEDDING_MODEL: str = "text-embedding-3-small"

    # App
    SECRET_KEY: str = "your-secret-key"
    CORS_ORIGINS: list = [
        "http://localhost:3005",
        "http://localhost:3000",
        "http://127.0.0.1:3005",
        "http://127.0.0.1:3000"
    ]

    class Config:
        env_file = ".env"


settings = Settings()