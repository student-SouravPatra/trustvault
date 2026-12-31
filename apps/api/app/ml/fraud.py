"""Explainable Remittance Fraud / Anomaly Detector (IsolationForest + feature attributions)."""

from __future__ import annotations

import os
import pickle
from typing import Any

import numpy as np

FRAUD_MODEL_VERSION = "iforest-remit-v1.0.0"
_MODEL_PATH = os.path.join("ml", "fraud", "artifacts", "fraud_model.pkl")

_BASELINE = {
    "amount_inr": (18000.0, 14000.0),
    "hour_of_day": (13.0, 4.5),
    "is_new_recipient": (0.2, 0.4),
    "tx_count_24h": (1.2, 0.8),
}


def score_transfer(
    *,
    amount_inr: float,
    hour_of_day: int = 12,
    is_new_recipient: bool = False,
    tx_count_24h: int = 1,
) -> dict[str, Any]:
    features = np.array(
        [[float(amount_inr), float(hour_of_day), 1.0 if is_new_recipient else 0.0, float(tx_count_24h)]],
        dtype=np.float32,
    )

    score = 0.0
    model_used = "heuristic_baseline"

    if os.path.exists(_MODEL_PATH):
        try:
            with open(_MODEL_PATH, "rb") as f:
                model = pickle.load(f)
            # decision_function returns negative for anomalies, positive for normal
            raw = float(model.decision_function(features)[0])
            score = float(np.clip(0.5 - raw * 1.8, 0.01, 0.99))
            model_used = "isolation_forest"
        except Exception:
            model_used = "heuristic_baseline"

    if model_used == "heuristic_baseline":
        amt_z = max(0.0, (amount_inr - _BASELINE["amount_inr"][0]) / _BASELINE["amount_inr"][1])
        night = 0.22 if (hour_of_day < 5 or hour_of_day >= 23) else 0.0
        new_r = 0.18 if is_new_recipient else 0.0
        vel_z = max(0.0, (tx_count_24h - _BASELINE["tx_count_24h"][0]) / _BASELINE["tx_count_24h"][1])
        score = float(np.clip(0.08 + 0.14 * amt_z + night + new_r + 0.12 * vel_z, 0.02, 0.98))

    reasons: list[str] = []
    if amount_inr >= 75000:
        reasons.append(f"Transfer amount (Rs. {int(amount_inr):,}) is significantly higher than typical family remittances.")
    if is_new_recipient:
        reasons.append("First-time recipient — please double-check name and phone number before confirming.")
    if hour_of_day < 5 or hour_of_day >= 23:
        reasons.append("Initiated late at night (unusual sending window).")
    if tx_count_24h >= 4:
        reasons.append(f"High sending frequency ({tx_count_24h} transfers in the last 24 hours).")

    flagged = score >= 0.62 or (amount_inr >= 100000 and is_new_recipient)
    if not reasons:
        reasons.append("Matches normal remittance pattern.")

    return {
        "score": round(score, 3),
        "flagged": flagged,
        "review_required": flagged,
        "reasons": reasons,
        "engine": model_used,
        "model_version": FRAUD_MODEL_VERSION,
    }
