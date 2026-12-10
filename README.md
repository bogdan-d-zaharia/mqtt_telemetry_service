# MQTT Telemetry Service (MVP)

Minimal FastAPI + PostgreSQL + Alembic + MQTT Worker service for tracking MQTT topic filters (`tracks`) and recording time-series sensor measurements (`readings`).

## Architecture

- **`api`** (`app/main.py`): FastAPI REST service for managing `tracks` and querying `readings`.
- **`worker`** (`app/worker.py`): Decoupled MQTT consumer that dynamically subscribes to registered `tracks` and stores matching readings in PostgreSQL.
- **`db`** (`postgres:16-alpine`): Relational storage with Alembic migrations.
- **`mosquitto`** (`eclipse-mosquitto:2`): Local dev/test MQTT broker on port `1883`.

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
# 1. Configure target MQTT broker
curl -X PUT http://localhost:8000/config \
  -H "Content-Type: application/json" \
  -d '{"broker_host": "mosquitto", "broker_port": 1883}'

# 2. Add a track
curl -X POST http://localhost:8000/tracks \
  -H "Content-Type: application/json" \
  -d '{"topic_filter": "home/kitchen/fridge/temp"}'

# 3. Publish via MQTT (picked up by worker)
docker compose exec mosquitto mosquitto_pub -t "home/kitchen/fridge/temp" -m '{"value": 4.2}'

# 4. Query history
curl "http://localhost:8000/readings?topic=home/kitchen/fridge/temp"
```

### Windows PowerShell (`Invoke-RestMethod`)

```powershell
# 1. Configure target MQTT broker
Invoke-RestMethod -Method Put -Uri http://localhost:8000/config -ContentType "application/json" -Body '{"broker_host":"mosquitto","broker_port":1883}'

# 2. Add a track
Invoke-RestMethod -Method Post -Uri http://localhost:8000/tracks -ContentType "application/json" -Body '{"topic_filter":"home/kitchen/fridge/temp"}'

# 3. Publish via MQTT (picked up by worker)
docker compose exec mosquitto mosquitto_pub -t "home/kitchen/fridge/temp" -m '{\"value\": 4.2}'

# 4. Query history
Invoke-RestMethod -Uri "http://localhost:8000/readings?topic=home/kitchen/fridge/temp"
```
