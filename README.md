# MQTT Telemetry Service (MVP)

Minimal FastAPI + PostgreSQL + Alembic service for tracking MQTT topic filters (`tracks`) and recording time-series sensor measurements (`readings`).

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

# 2. Record readings
curl -X POST http://localhost:8000/readings \
  -H "Content-Type: application/json" \
  -d '{"topic": "home/kitchen/fridge/temp", "value": 4.2}'

# 3. Query history
curl "http://localhost:8000/readings?topic=home/kitchen/fridge/temp"
```

### Windows PowerShell (`Invoke-RestMethod`)

```powershell
# 1. Add a track
Invoke-RestMethod -Method Post -Uri http://localhost:8000/tracks -ContentType "application/json" -Body '{"topic_filter":"home/kitchen/fridge/temp"}'

# 2. Record readings
Invoke-RestMethod -Method Post -Uri http://localhost:8000/readings -ContentType "application/json" -Body '{"topic":"home/kitchen/fridge/temp","value":4.2}'

# 3. Query history
Invoke-RestMethod -Uri "http://localhost:8000/readings?topic=home/kitchen/fridge/temp"
```
