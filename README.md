# MQTT Telemetry Service (MVP)

Minimal FastAPI + PostgreSQL + Alembic + MQTT Worker service for tracking MQTT topic filters (`tracks`) and recording time-series sensor measurements (`readings`).

## Architecture

- **`api`** (`app/main.py`): FastAPI REST service for managing `tracks` and querying `readings`.
- **`worker`** (`app/worker.py`): Decoupled MQTT consumer subscribed to `#` that matches incoming topics against `tracks` and stores readings in PostgreSQL.
- **`db`** (`postgres:16-alpine`): Relational storage with Alembic migrations.
- **`mosquitto`** (`eclipse-mosquitto:2`): Local dev/test MQTT broker on port `1883` (in production, point `MQTT_BROKER_HOST` and `MQTT_BROKER_PORT` to your external broker).

## Quick Start

```bash
docker compose up -d --build
```

API docs (Swagger): http://localhost:8000/docs

## Run Integration Tests

```bash
docker compose exec api pytest -v
```

## Example: Fridge Temperature

### Linux / macOS / Git Bash (`curl`)

```bash
# 1. Add a track
curl -X POST http://localhost:8000/tracks \
  -H "Content-Type: application/json" \
  -d '{"topic_filter": "home/kitchen/fridge/temp"}'

# 2. Publish via MQTT (picked up by worker) or HTTP
docker compose exec mosquitto mosquitto_pub -t "home/kitchen/fridge/temp" -m '{"value": 4.2}'

# 3. Query history
curl "http://localhost:8000/readings?topic=home/kitchen/fridge/temp"
```

### Windows PowerShell (`Invoke-RestMethod`)

```powershell
# 1. Add a track
Invoke-RestMethod -Method Post -Uri http://localhost:8000/tracks -ContentType "application/json" -Body '{"topic_filter":"home/kitchen/fridge/temp"}'

# 2. Publish via MQTT (picked up by worker)
docker compose exec mosquitto mosquitto_pub -t "home/kitchen/fridge/temp" -m '{\"value\": 4.2}'

# 3. Query history
Invoke-RestMethod -Uri "http://localhost:8000/readings?topic=home/kitchen/fridge/temp"
```
