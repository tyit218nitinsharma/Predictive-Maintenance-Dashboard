"""Simulated sensor stream. Sends readings to the API at a configurable interval."""
import os, time, random, requests

API_URL = os.getenv("API_URL", "http://api:8000")
INTERVAL = float(os.getenv("SIMULATOR_INTERVAL", "2"))

def generate():
    # Occasional elevated readings make the demo dashboard and alerts meaningful.
    stressed = random.random() < 0.12
    return {
        "equipment_id": random.choice(["PUMP-001", "MOTOR-002", "COMPRESSOR-003"]),
        "temperature": round(random.gauss(96 if stressed else 70, 5), 2),
        "vibration": round(max(0.1, random.gauss(3.4 if stressed else 1.1, 0.45)), 2),
        "pressure": round(max(2, random.gauss(4.5 if stressed else 7.1, 0.5)), 2),
        "rpm": round(max(700, random.gauss(1750 if stressed else 1500, 100)), 2),
        "current": round(max(5, random.gauss(29 if stressed else 21, 2)), 2),
    }

if __name__ == "__main__":
    while True:
        try:
            response = requests.post(f"{API_URL}/predict", json=generate(), timeout=5)
            response.raise_for_status()
            print(response.json(), flush=True)
        except requests.RequestException as exc:
            print(f"API unavailable: {exc}", flush=True)
        time.sleep(INTERVAL)
