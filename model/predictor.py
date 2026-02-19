"""Risk prediction and reason generation from wallet features."""

from pathlib import Path
from typing import Any

import joblib

from features.extractor import FEATURE_ORDER

MODEL_PATH = Path(__file__).resolve().parent.parent / "models" / "model.pkl"

_loaded: dict[str, Any] | None = None


def _load_model() -> dict[str, Any]:
    global _loaded
    if _loaded is None:
        _loaded = joblib.load(MODEL_PATH)
    return _loaded


def generate_reasons(features: dict[str, Any]) -> list[str]:
    """Generate human-readable risk reasons from features."""
    reasons = []

    wallet_age = features.get("wallet_age_days", 0) or 0
    tx_count = features.get("tx_count", 0) or 0
    balance = features.get("balance_eth", 0) or 0
    is_contract = features.get("is_contract", False)
    avg_gas = features.get("avg_gas", 0) or 0
    token_tx_count = features.get("token_tx_count", 0) or 0

    wallet_age = wallet_age if isinstance(wallet_age, (int, float)) else 0
    tx_count = tx_count if isinstance(tx_count, (int, float)) else 0
    balance = balance if isinstance(balance, (int, float)) else 0
    avg_gas = avg_gas if isinstance(avg_gas, (int, float)) else 0
    token_tx_count = token_tx_count if isinstance(token_tx_count, (int, float)) else 0

    established = tx_count > 50 and balance > 1 and wallet_age > 365

    if wallet_age < 7:
        reasons.append("Новый кошелёк")

    if tx_count < 5:
        reasons.append("Низкая активность")

    if balance < 0.01:
        reasons.append("Минимальный баланс")

    if is_contract and not established:
        reasons.append("Контракт, не EOA")

    if avg_gas == 0 and tx_count > 0:
        reasons.append("Нет данных о газе")

    if token_tx_count == 0 and tx_count > 3 and not is_contract:
        reasons.append("Нет токен-транзакций")

    return reasons


def predict(features: dict[str, Any]) -> tuple[int, list[str]]:
    """
    Predict risk score (0-100, higher = safer) and reasons.
    Returns (score, reasons).
    """
    data = _load_model()
    model = data["model"]
    feature_order = data.get("feature_order", FEATURE_ORDER)

    X = [[float(features.get(k, 0 if k != "is_contract" else False)) for k in feature_order]]

    pred = model.predict(X)[0]
    decision = model.decision_function(X)[0]

    min_df = -0.1
    max_df = 0.1
    raw_score = max(min_df, min(max_df, decision))
    normalized = (raw_score - min_df) / (max_df - min_df) if max_df > min_df else 0.5
    score = int(round(normalized * 100))
    score = max(0, min(100, score))

    if pred == -1:
        score = min(score, 40)

    tx_count = features.get("tx_count", 0) or 0
    balance = features.get("balance_eth", 0) or 0
    wallet_age = features.get("wallet_age_days", 0) or 0
    if isinstance(tx_count, (int, float)) and isinstance(balance, (int, float)) and isinstance(wallet_age, (int, float)):
        if tx_count > 100 and balance > 10 and wallet_age > 365:
            score = max(score, 75)
        elif tx_count > 50 and balance > 1 and wallet_age > 180:
            score = max(score, 60)

    reasons = generate_reasons(features)
    return score, reasons
