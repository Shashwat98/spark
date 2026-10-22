"""Application settings, read from the repo-root .env and the environment."""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# backend/app/config.py -> repo root
ROOT_ENV_FILE = Path(__file__).resolve().parents[2] / ".env"

MIN_API_TOKEN_LENGTH = 32


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=ROOT_ENV_FILE,
        env_file_encoding="utf-8",
        extra="ignore",  # .env also holds settings for later phases and docker compose
    )

    database_url: str
    app_env: Literal["dev", "prod"] = "dev"
    api_host: str = "127.0.0.1"
    api_port: int = 8000
    # Optional here so alembic and scripts run without it; the API refuses to start
    # without one (app.main), and auth fails closed if it's somehow missing.
    spark_api_token: SecretStr | None = None

    @field_validator("spark_api_token", mode="before")
    @classmethod
    def _blank_token_is_unset(cls, value: object) -> object:
        return None if value in ("", None) else value

    @field_validator("spark_api_token")
    @classmethod
    def _token_is_long(cls, value: SecretStr | None) -> SecretStr | None:
        if value is not None and len(value.get_secret_value()) < MIN_API_TOKEN_LENGTH:
            raise ValueError(
                f"SPARK_API_TOKEN must be at least {MIN_API_TOKEN_LENGTH} characters; "
                'generate one with: python -c "import secrets; print(secrets.token_urlsafe(48))"'
            )
        return value


@lru_cache
def get_settings() -> Settings:
    return Settings()
