from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Internal application settings loaded from environment variables."""

    database_url: str = "postgresql+psycopg://telemetry:telemetry@localhost:5432/telemetry"
    # TODO: Have them configurable from the application's address.
    mqtt_broker_host: str = "localhost"
    mqtt_broker_port: int = 1883
    mqtt_sync_interval_seconds: int = 5

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
