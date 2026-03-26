from functools import lru_cache
from typing import Literal, Optional

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "AI Radar API"
    app_version: str = "0.2.0"
    app_env: str = Field(default="development", alias="APP_ENV")
    api_v1_prefix: str = "/api/v1"
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")
    request_timeout_seconds: int = Field(default=45, alias="REQUEST_TIMEOUT_SECONDS")
    database_url: str = Field(default="sqlite:///./ai_radar.db", alias="DATABASE_URL")

    search_provider: Literal["mock", "real"] = Field(default="mock", alias="SEARCH_PROVIDER")
    search_fallback_to_mock: bool = Field(default=True, alias="SEARCH_FALLBACK_TO_MOCK")
    serper_api_key: Optional[str] = Field(default=None, alias="SERPER_API_KEY")
    serper_api_url: str = Field(
        default="https://google.serper.dev/search",
        alias="SERPER_API_URL",
    )

    llm_provider: Literal["mock", "openai"] = Field(default="mock", alias="LLM_PROVIDER")
    openai_api_key: Optional[str] = Field(default=None, alias="OPENAI_API_KEY")
    openai_base_url: Optional[str] = Field(default=None, alias="OPENAI_BASE_URL")
    openai_model: str = Field(default="gpt-4.1-mini", alias="OPENAI_MODEL")

    frontend_api_base_url: str = Field(
        default="http://127.0.0.1:8000",
        alias="FRONTEND_API_BASE_URL",
    )

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        populate_by_name=True,
    )

    def require_openai_config(self) -> None:
        if not self.openai_api_key:
            raise ValueError(
                "OPENAI_API_KEY is required when LLM_PROVIDER=openai. "
                "Please add it to your .env file."
            )

    def search_uses_real_provider(self) -> bool:
        return self.search_provider == "real"


@lru_cache
def get_settings() -> Settings:
    return Settings()
