"""FastAPI application for wallet risk scoring."""

import os
from typing import Any

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from features.extractor import FeatureExtractor
from model.predictor import predict

load_dotenv()

app = FastAPI(title="Wallet Risk Scorer")

RPC_URL = os.getenv("RPC_URL") or "https://eth.llamarpc.com"
ETHERSCAN_API_KEY = os.getenv("ETHERSCAN_API_KEY") or ""

_extractor: FeatureExtractor | None = None


def get_extractor() -> FeatureExtractor:
    global _extractor
    if _extractor is None:
        _extractor = FeatureExtractor(RPC_URL, ETHERSCAN_API_KEY or None)
    return _extractor


class ScoreRequest(BaseModel):
    address: str


class ScoreResponse(BaseModel):
    score: int
    reasons: list[str]
    features: dict[str, Any]


@app.get("/health")
def health() -> dict[str, str]:
    """Health check endpoint."""
    return {"status": "ok"}


@app.post("/score", response_model=ScoreResponse)
def score_wallet(req: ScoreRequest) -> ScoreResponse:
    """Score a wallet address and return risk score, reasons, and features."""
    extractor = get_extractor()
    try:
        features = extractor.extract(req.address)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Feature extraction failed: {e}")

    try:
        score, reasons = predict(features)
    except FileNotFoundError:
        raise HTTPException(
            status_code=503,
            detail="Model not loaded. Run: python scripts/train.py",
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Prediction failed: {e}")

    features_out = {}
    for k, v in features.items():
        if isinstance(v, bool):
            features_out[k] = v
        elif isinstance(v, (int, float)):
            features_out[k] = float(v)
        else:
            features_out[k] = v
    return ScoreResponse(score=score, reasons=reasons, features=features_out)
