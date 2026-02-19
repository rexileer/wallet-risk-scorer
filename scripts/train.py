"""Train Isolation Forest on synthetic wallet data."""

import random
import sys
from pathlib import Path

# Ensure project root is on path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import joblib
import numpy as np
from sklearn.ensemble import IsolationForest

from features.extractor import FEATURE_ORDER

MODELS_DIR = Path(__file__).resolve().parent.parent / "models"
MODEL_PATH = MODELS_DIR / "model.pkl"


def generate_synthetic_data(n_normal: int = 560, n_anomaly: int = 140) -> tuple[np.ndarray, np.ndarray]:
    """Generate synthetic wallet feature samples."""
    rng = np.random.default_rng(42)
    random.seed(42)

    samples = []
    labels = []

    for _ in range(n_normal):
        tx_count = int(rng.uniform(50, 500))
        balance_eth = float(rng.uniform(0.1, 10.0))
        wallet_age_days = float(rng.uniform(90, 500))
        avg_gas = float(rng.uniform(21000, 150000))
        is_contract = 0
        token_tx_count = int(rng.uniform(0, tx_count // 2))
        samples.append([tx_count, balance_eth, wallet_age_days, avg_gas, is_contract, token_tx_count])
        labels.append(1)

    for _ in range(n_anomaly):
        tx_count = int(rng.uniform(0, 5))
        balance_eth = float(rng.uniform(0.0, 0.01))
        wallet_age_days = float(rng.uniform(0, 7))
        avg_gas = float(rng.uniform(0, 100000)) if tx_count > 0 else 0.0
        is_contract = rng.choice([0, 1], p=[0.3, 0.7])
        token_tx_count = int(rng.uniform(0, 2))
        samples.append([tx_count, balance_eth, wallet_age_days, avg_gas, is_contract, token_tx_count])
        labels.append(-1)

    combined = list(zip(samples, labels))
    random.shuffle(combined)
    samples = [s[0] for s in combined]
    labels = [s[1] for s in combined]

    X = np.array(samples, dtype=np.float64)
    y = np.array(labels)
    return X, y


def main() -> None:
    """Train and save the Isolation Forest model."""
    MODELS_DIR.mkdir(parents=True, exist_ok=True)

    X, _ = generate_synthetic_data()
    model = IsolationForest(
        n_estimators=100,
        contamination=0.2,
        random_state=42,
    )
    model.fit(X)

    joblib.dump({"model": model, "feature_order": FEATURE_ORDER}, MODEL_PATH)
    print(f"Model saved to {MODEL_PATH}")


if __name__ == "__main__":
    main()
