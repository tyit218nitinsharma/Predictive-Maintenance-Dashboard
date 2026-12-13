import os
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.metrics import classification_report
from joblib import dump, load

FEATURES = ["temperature", "vibration", "pressure", "rpm", "current"]

def make_training_data(n=6000, seed=42):
    """Create reproducible example data; replace with labeled plant history in production."""
    rng = np.random.default_rng(seed)
    temperature = rng.normal(70, 12, n).clip(25, 125)
    vibration = rng.lognormal(0.0, 0.45, n).clip(0.1, 8)
    pressure = rng.normal(7.0, 1.1, n).clip(2, 12)
    rpm = rng.normal(1500, 180, n).clip(700, 2200)
    current = rng.normal(22, 4.5, n).clip(5, 40)
    risk = (
        0.045 * (temperature - 75)
        + 0.85 * (vibration - 1.5)
        + 0.32 * (6.2 - pressure)
        + 0.006 * (current - 23)
        + 0.0015 * (rpm - 1500)
        + rng.normal(0, 1.1, n)
    )
    probability = 1 / (1 + np.exp(-risk))
    y = (probability > 0.72).astype(int)
    # Ensure both classes are represented.
    return np.column_stack([temperature, vibration, pressure, rpm, current]), y

def train_model(path="artifacts/model.joblib"):
    X, y = make_training_data()
    model = Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("classifier", RandomForestClassifier(
            n_estimators=160, max_depth=12, min_samples_leaf=3,
            class_weight="balanced", random_state=42, n_jobs=-1
        ))
    ])
    model.fit(X, y)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    dump(model, path)
    return model

def get_model(path="artifacts/model.joblib"):
    return load(path) if os.path.exists(path) else train_model(path)
