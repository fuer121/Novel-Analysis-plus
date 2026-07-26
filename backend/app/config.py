from functools import lru_cache

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    database_url: str = ""
    dify_base_url: str = ""
    dify_api_key: SecretStr | None = None
    diagnostic_timeout_seconds: float = Field(default=3.0, gt=0)
    worker_poll_seconds: float = Field(default=30.0, gt=0)

    @property
    def dify_is_configured(self) -> bool:
        return bool(self.dify_base_url.strip() and self.dify_api_key)


@lru_cache
def get_settings() -> Settings:
    return Settings()
