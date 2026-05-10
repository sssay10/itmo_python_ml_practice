"""Application settings loaded from environment (and optional repo-root ``.env``)."""

from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

_REPO_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=_REPO_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_env: str = Field(default="local", alias="APP_ENV")
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")

    database_url: str = Field(
        default="postgresql+psycopg://postgres:postgres@localhost:5432/wine_ml",
        alias="DATABASE_URL",
    )
    redis_url: str = Field(default="redis://localhost:6379/0", alias="REDIS_URL")

    jwt_secret_key: str = Field(default="dev-insecure-change-me", alias="JWT_SECRET_KEY")
    jwt_algorithm: str = Field(default="HS256", alias="JWT_ALGORITHM")
    access_token_expire_minutes: int = Field(default=60, alias="ACCESS_TOKEN_EXPIRE_MINUTES")

    model_version: str = Field(default="stub", alias="MODEL_VERSION")
    model_artifact_path: str | None = Field(
        default=None,
        alias="MODEL_ARTIFACT_PATH",
        description="Optional path to joblib pipeline; relative paths are resolved from backend/.",
    )

    prediction_base_price_credits: int = Field(default=100, alias="PREDICTION_BASE_PRICE_CREDITS")
    welcome_credits: int = Field(default=1000, alias="WELCOME_CREDITS")

    expose_metrics: bool = Field(default=True, alias="EXPOSE_METRICS")


settings = Settings()
