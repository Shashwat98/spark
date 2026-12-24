"""Application settings, read from the repo-root .env and the environment."""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# backend/app/config.py -> repo root
ROOT_ENV_FILE = Path(__file__).resolve().parents[2] / ".env"

MIN_API_TOKEN_LENGTH = 32


class LlmRoute(BaseModel):
    """One task's route in LLM_ROUTES (ARCHITECTURE §7). Unlisted tasks use the local default."""

    provider: Literal["local", "external"] = "local"
    model: str | None = None  # defaults to LLM_MODEL (or EMBED_MODEL for embeddings)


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

    # Export and backup (P1-18, D-031). Outside the repo; unset means export is unavailable.
    export_dir: Path | None = None
    # pg_dump runs inside the Postgres container, so it always matches the server's version.
    pg_dump_container: str = "spark-db"
    docker_bin: str = "docker"
    # The nightly export (03:00, laptop time) runs in the API process.
    nightly_export: bool = True
    # Attachments (P2-09): uploaded files live in DATA_DIR/attachments, outside the repo and
    # never in Postgres. Unset means uploads wait on the device until it's set.
    data_dir: Path | None = None

    # LLM (Phase 2, D-067). 127.0.0.1, not localhost: on Windows localhost tries IPv6 first
    # and costs ~2 s per request.
    ollama_base_url: str = "http://127.0.0.1:11434/v1"
    llm_model: str | None = None
    embed_model: str | None = None
    embed_dim: int | None = None
    # Per-task routes, as JSON: {"link_judge": {"model": "gemma4:e4b"}}. A task can move to an
    # external OpenAI-compatible API here, but private content is always kept local (router.py).
    llm_routes: dict[str, LlmRoute] = {}
    llm_external_base_url: str | None = None
    llm_external_api_key: SecretStr | None = None
    # Sent in the User-Agent when Spark reads pages and papers (ARCHITECTURE §8).
    radar_contact_email: str | None = None
    # Optional: a Semantic Scholar API key raises its rate limit (the radar, P2-13).
    semantic_scholar_api_key: SecretStr | None = None
    # Google Calendar (P3-10, D-097, D-108): the owner's own OAuth client, type "Desktop
    # app" (docs/SETUP_CALENDAR.md). Unset means Settings explains how to add it.
    google_client_id: str | None = None
    google_client_secret: SecretStr | None = None

    @field_validator(
        "spark_api_token",
        "export_dir",
        "data_dir",
        "llm_model",
        "embed_model",
        "llm_external_base_url",
        "llm_external_api_key",
        "radar_contact_email",
        "semantic_scholar_api_key",
        "google_client_id",
        "google_client_secret",
        mode="before",
    )
    @classmethod
    def _blank_is_unset(cls, value: object) -> object:
        return None if value in ("", None) else value

    @field_validator("embed_dim", mode="before")
    @classmethod
    def _blank_dim_is_unset(cls, value: object) -> object:
        return None if value in ("", None) else value

    @field_validator("llm_routes", mode="before")
    @classmethod
    def _blank_routes_are_empty(cls, value: object) -> object:
        return {} if value in ("", None) else value

    @property
    def ollama_root(self) -> str:
        """Ollama's own API root (for /api/tags), from the OpenAI-compatible base URL."""
        return self.ollama_base_url.rstrip("/").removesuffix("/v1")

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
