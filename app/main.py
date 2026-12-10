from fastapi import FastAPI

from app.routers import config, health, readings, tracks

app = FastAPI(
    title="MQTT Telemetry Service",
    version="0.1.0",
    description="Minimal telemetry tracking service for MQTT topic filters and readings.",
)

app.include_router(health.router)
app.include_router(config.router)
app.include_router(tracks.router)
app.include_router(readings.router)
