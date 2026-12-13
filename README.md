# Predictive Maintenance Dashboard

A runnable demonstration of an end-to-end predictive-maintenance pipeline:
simulated sensor stream → REST ingestion → missing-value handling → binary
failure classifier → threshold alert/webhook → live Streamlit dashboard.

## Features

- Five sensor metrics: temperature, vibration, pressure, RPM and current.
- Simulated telemetry for three equipment IDs (configurable interval).
- Random Forest binary classifier estimates probability of failure within a
  24-hour planning window. The included training set is synthetic.
- Median imputation handles missing sensor fields.
- Alert when probability is at least `0.7`; a five-minute per-equipment
  cooldown reduces duplicate notifications.
- Optional JSON webhook delivery.
- Docker Compose deployment for API, dashboard and simulator.

## Run with Docker (recommended)

Prerequisite: Docker Desktop or Docker Engine with the Compose plugin.

```bash
docker compose up --build
```

Open:
- Dashboard: http://localhost:8501
- API documentation: http://localhost:8000/docs
- Health check: http://localhost:8000/health

The simulator posts a reading every two seconds. Stop with `Ctrl+C`; remove
containers with `docker compose down`. To also remove the persisted model
volume, use `docker compose down -v`.

## Run locally

Use Python 3.11 or newer.

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

In another terminal, start the simulator:
```bash
API_URL=http://localhost:8000 python -m app.simulator
```

In a third terminal, start the dashboard:
```bash
API_URL=http://localhost:8000 streamlit run dashboard.py
```
On Windows PowerShell, set the environment variable first:
`$env:API_URL="http://localhost:8000"`.

## API

`POST /predict` accepts JSON such as:

```json
{
  "equipment_id": "PUMP-001",
  "temperature": 91.2,
  "vibration": 3.1,
  "pressure": 4.8,
  "rpm": 1720,
  "current": 28.4
}
```

Fields may be omitted or set to `null`; the model pipeline imputes missing
numeric values using training medians. `GET /metrics?limit=100` returns recent
predictions. `GET /config` exposes the active threshold.

## Configure alerts

Set `ALERT_WEBHOOK_URL` on the `api` service in `docker-compose.yml` to an
endpoint that accepts a JSON POST. Then restart:

```bash
docker compose up -d --build api
```

Without a webhook URL, alerts are written to the API container logs:
`docker compose logs -f api`.

Change `ALERT_THRESHOLD` to tune the threshold. The default is `0.7`.

## Model training and real plant data

The demo trains a Random Forest when the API starts and saves it under
`artifacts/model.joblib`. `app/model.py` contains the training-data generator.
For real deployment:

1. Replace `make_training_data()` with historical, timestamped sensor data.
2. Label each row `1` if the asset failed within the following 24 hours,
   otherwise `0`; prevent future-data leakage when building features.
3. Split chronologically by time and preferably by equipment/asset. Evaluate
   precision, recall, PR-AUC, calibration and false-alert rate.
4. Address class imbalance, asset-specific baselines and maintenance events.
5. Validate the model with plant engineers before enabling automated actions.
6. Retrain and version the model on a schedule; monitor drift and performance.

The bundled synthetic model is for demonstration and coursework, not a
validated industrial safety or maintenance decision system.

## Production hardening checklist

- Use Kafka (or the plant's message broker) for durable high-volume ingestion;
  this starter uses a simulator posting to HTTP.
- Add authentication, TLS, secrets management, request-rate limits and audit logs.
- Persist readings and predictions in a time-series database.
- Add schema validation, out-of-range checks, deduplication and late-event handling.
- Monitor missingness, sensor drift, model drift, API latency and alert delivery.
- Add retries/dead-letter handling for webhook failures and durable alert state.
- Use time-series cross-validation and threshold tuning with actual operating costs.

## Project structure

```text
predictive_maintenance_dashboard/
├── app/
│   ├── __init__.py
│   ├── main.py          # FastAPI ingestion, prediction and alert endpoint
│   ├── model.py         # Synthetic training data and Random Forest pipeline
│   └── simulator.py     # Simulated streaming sensor producer
├── dashboard.py        # Streamlit live dashboard
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
└── README.md
```
