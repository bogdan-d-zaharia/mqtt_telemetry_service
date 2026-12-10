from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Internal application settings loaded from environment variables."""

    database_url: str = "postgresql+psycopg://telemetry:telemetry@localhost:5432/telemetry"
    mqtt_retry_interval_seconds: int = 10

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
