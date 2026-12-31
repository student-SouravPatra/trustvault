"""Train and evaluate TrustVault ELA-spatial forgery classifier on a synthetic labeled set.

Generates clean vs. region-tampered document images, extracts real Error-Level Analysis (ELA)
features, fits a regularized logistic classifier using NumPy gradient descent, and exports:
  - ml/forgery/artifacts/forgery_weights.json
  - ml/forgery/artifacts/metrics.json
"""

from __future__ import annotations

import argparse
import io
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))
from apps.api.app.ml.forgery import compute_ela_features  # noqa: E402


def _make_doc_image(rng: np.random.Generator, tampered: bool) -> bytes:
    img = Image.new("RGB", (240, 180), (248, 245, 238))
    draw = ImageDraw.Draw(img)
    # Draw fake clean document lines
    for y in range(24, 156, 18):
        shade = int(rng.integers(35, 70))
        draw.rectangle([20, y, int(rng.integers(140, 215)), y + 6], fill=(shade, shade, shade))
    # Save once uniformly at JPEG q=90
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=90)
    buf.seek(0)
    base = Image.open(buf).convert("RGB")

    if tampered:
        # Paste a crisp, differently compressed high-contrast patch (simulating altered number/stamp)
        overlay = ImageDraw.Draw(base)
        px = int(rng.integers(10, 140))
        py = int(rng.integers(10, 100))
        overlay.rectangle([px, py, px + 80, py + 45], fill=(255, 255, 255))
        overlay.text((px + 6, py + 12), "Rs. 99,500", fill=(180, 10, 10))
        overlay.rectangle([px + 2, py + 2, px + 78, py + 43], outline=(200, 20, 20), width=2)

    out = io.BytesIO()
    base.save(out, format="JPEG", quality=98)
    return out.getvalue()


def _extract_vec(raw: bytes) -> list[float]:
    f = compute_ela_features(raw, quality=88)
    return [
        float(f["mean_error"]),
        float(f["std_error"]),
        float(f["max_region_ratio"] - 1.0),
        float(len(f["hot_regions"])),
    ]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--samples", type=int, default=160)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    rng = np.random.default_rng(args.seed)
    X_list, y_list = [], []
    for i in range(args.samples):
        is_tampered = (i % 2) == 1
        img_bytes = _make_doc_image(rng, tampered=is_tampered)
        X_list.append(_extract_vec(img_bytes))
        y_list.append(1.0 if is_tampered else 0.0)

    X = np.array(X_list, dtype=np.float32)
    y = np.array(y_list, dtype=np.float32)

    split = int(len(X) * 0.75)
    X_tr, X_te = X[:split], X[split:]
    y_tr, y_te = y[:split], y[split:]

    w = np.zeros(X.shape[1], dtype=np.float32)
    b = 0.0
    lr = 0.08
    for _ in range(600):
        logits = np.clip(X_tr @ w + b, -20.0, 20.0)
        preds = 1.0 / (1.0 + np.exp(-logits))
        err = preds - y_tr
        w -= lr * ((X_tr.T @ err) / len(y_tr) + 0.01 * w)
        b -= lr * float(err.mean())

    te_probs = 1.0 / (1.0 + np.exp(-np.clip(X_te @ w + b, -20.0, 20.0)))
    te_preds = (te_probs >= 0.5).astype(np.float32)

    tp = int(((te_preds == 1) & (y_te == 1)).sum())
    tn = int(((te_preds == 0) & (y_te == 0)).sum())
    fp = int(((te_preds == 1) & (y_te == 0)).sum())
    fn = int(((te_preds == 0) & (y_te == 1)).sum())

    acc = (tp + tn) / max(1, len(y_te))
    precision = tp / max(1, tp + fp)
    recall = tp / max(1, tp + fn)
    f1 = 2 * precision * recall / max(1e-6, precision + recall)
    fpr = fp / max(1, fp + tn)

    out_dir = os.path.join(os.path.dirname(__file__), "artifacts")
    os.makedirs(out_dir, exist_ok=True)

    weights_payload = {
        "model_version": "ela-spatial-v1.1.0",
        "weights": {
            "w_mean": round(float(w[0]), 5),
            "w_std": round(float(w[1]), 5),
            "w_max_ratio": round(float(w[2]), 5),
            "w_hot_cells": round(float(w[3]), 5),
            "bias": round(float(b), 5),
        },
    }
    metrics_payload = {
        "model_version": "ela-spatial-v1.1.0",
        "dataset": "synthetic_ela_benchmark",
        "total_samples": args.samples,
        "train_samples": split,
        "test_samples": len(y_te),
        "accuracy": round(float(acc), 4),
        "precision": round(float(precision), 4),
        "recall": round(float(recall), 4),
        "f1": round(float(f1), 4),
        "false_positive_rate": round(float(fpr), 4),
        "confusion_matrix": {"tp": tp, "tn": tn, "fp": fp, "fn": fn},
    }

    with open(os.path.join(out_dir, "forgery_weights.json"), "w", encoding="utf-8") as f:
        json.dump(weights_payload, f, indent=2)
    with open(os.path.join(out_dir, "metrics.json"), "w", encoding="utf-8") as f:
        json.dump(metrics_payload, f, indent=2)

    print(json.dumps(metrics_payload, indent=2))


if __name__ == "__main__":
    main()
