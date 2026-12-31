"""Train and evaluate IsolationForest remittance fraud/anomaly detector."""

from __future__ import annotations

import argparse
import json
import os
import pickle

import numpy as np
from sklearn.ensemble import IsolationForest


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--samples", type=int, default=800)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    rng = np.random.default_rng(args.seed)

    n_normal = int(args.samples * 0.9)
    n_anom = args.samples - n_normal

    # Normal family remittance patterns: [amount_inr, hour_of_day, is_new_recipient, tx_count_24h]
    normal = np.column_stack([
        rng.normal(16000, 7500, n_normal).clip(1500, 48000),
        rng.normal(14, 3.8, n_normal).clip(7, 22),
        rng.binomial(1, 0.15, n_normal),
        rng.poisson(1.1, n_normal).clip(1, 3),
    ])

    # Anomalous patterns: large spikes, late night, new recipient, burst velocity
    anomalies = np.column_stack([
        rng.uniform(85000, 250000, n_anom),
        rng.choice([0, 1, 2, 3, 23], n_anom),
        rng.binomial(1, 0.85, n_anom),
        rng.integers(4, 9, n_anom),
    ])

    X_train = normal[: int(n_normal * 0.8)]
    X_test = np.vstack([normal[int(n_normal * 0.8) :], anomalies])
    y_test = np.concatenate([np.zeros(len(normal) - int(n_normal * 0.8)), np.ones(n_anom)])

    model = IsolationForest(n_estimators=150, contamination=0.06, random_state=args.seed)
    model.fit(X_train)

    preds = (model.predict(X_test) == -1).astype(int)
    tp = int(((preds == 1) & (y_test == 1)).sum())
    tn = int(((preds == 0) & (y_test == 0)).sum())
    fp = int(((preds == 1) & (y_test == 0)).sum())
    fn = int(((preds == 0) & (y_test == 1)).sum())

    precision = tp / max(1, tp + fp)
    recall = tp / max(1, tp + fn)
    f1 = 2 * precision * recall / max(1e-6, precision + recall)
    fpr = fp / max(1, fp + tn)

    out_dir = os.path.join(os.path.dirname(__file__), "artifacts")
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "fraud_model.pkl"), "wb") as f:
        pickle.dump(model, f)

    metrics = {
        "model_version": "iforest-remit-v1.0.0",
        "algorithm": "IsolationForest",
        "train_samples": len(X_train),
        "test_samples": len(X_test),
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1": round(f1, 4),
        "false_positive_rate": round(fpr, 4),
        "confusion_matrix": {"tp": tp, "tn": tn, "fp": fp, "fn": fn},
    }
    with open(os.path.join(out_dir, "metrics.json"), "w", encoding="utf-8") as f:
        json.dump(metrics, f, indent=2)

    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
