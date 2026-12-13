import os, time, threading, logging
from collections import deque
from datetime import datetime, timezone
from typing import Optional
import requests
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from app.model import FEATURES, get_model

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("maintenance")
THRESHOLD = float(os.getenv("ALERT_THRESHOLD", "0.7"))
WEBHOOK_URL = os.getenv("ALERT_WEBHOOK_URL", "")
model = get_model()
records = deque(maxlen=500)
last_alert = {}
app = FastAPI(title="Predictive Maintenance API", version="1.0.0")

class SensorReading(BaseModel):
    equipment_id: str = "PUMP-001"
    temperature: Optional[float] = Field(None, ge=-50, le=250)
    vibration: Optional[float] = Field(None, ge=0, le=100)
    pressure: Optional[float] = Field(None, ge=0, le=1000)
    rpm: Optional[float] = Field(None, ge=0, le=100000)
    current: Optional[float] = Field(None, ge=0, le=10000)

def send_alert(reading, probability):
    payload = {
        "event": "predicted_failure",
        "equipment_id": reading["equipment_id"],
        "failure_probability": round(probability, 4),
        "threshold": THRESHOLD,
        "timestamp": reading["timestamp"],
        "message": "Predicted failure risk exceeded configured threshold."
    }
    log.warning("ALERT %s", payload)
    if WEBHOOK_URL:
        try:
            response = requests.post(WEBHOOK_URL, json=payload, timeout=5)
            response.raise_for_status()
        except requests.RequestException:
            log.exception("Webhook delivery failed")

@app.get("/health")
def health():
    return {"status": "ok", "model_loaded": model is not None}

@app.get("/config")
def config():
    return {"features": FEATURES, "alert_threshold": THRESHOLD}

@app.post("/predict")
def predict(reading: SensorReading):
    values = reading.model_dump() if hasattr(reading, "model_dump") else reading.dict()
    feature_values = [values.get(name) for name in FEATURES]
    try:
        probability = float(model.predict_proba([feature_values])[0][1])
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    result = {
        **values,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "failure_probability": probability,
        "alert": probability >= THRESHOLD
    }
    records.appendleft(result)
    if result["alert"]:
        now = time.time()
        # Cooldown avoids flooding: at most one alert per equipment every 5 minutes.
        if now - last_alert.get(reading.equipment_id, 0) >= 300:
            send_alert(result, probability)
            last_alert[reading.equipment_id] = now
    return result

@app.get("/metrics")
def metrics(limit: int = 100):
    return list(records)[:max(1, min(limit, 500))]
