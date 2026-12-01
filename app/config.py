from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application configuration loaded from environment variables."""

    database_url: str = "postgresql+psycopg://telemetry:telemetry@localhost:5432/telemetry"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
