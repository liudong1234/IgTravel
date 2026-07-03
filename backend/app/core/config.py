from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent

class Settings(BaseSettings):
    app_name: str = "IgTraval API"
    app_env: str = "local"
    backend_cors_origins: list[str] = Field(default_factory=lambda: ["http://localhost:5173"])
    amap_api_key: str | None = None
    qweather_api_key: str | None = None
    ai_provider: str = "deepseek"
    ai_api_key: str | None = None
    ai_base_url: str = "https://api.deepseek.com"
    ai_model: str = "deepseek-v4-pro"
    openai_api_key: str | None = None
    openai_model: str = "gpt-4o-mini"

    qweather_api_key: str | None = None
    qweather_api_host: str | None = None

    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
