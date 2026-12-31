# Responsible AI Model Card (`MODEL_CARD.md`)

All AI checks in TrustVault are **assistive and explainable**. Model versions are logged with every decision in `audit_logs` and document records. **No user is ever auto-rejected.**

---

## 1. Document Forgery Pre-Check (`ela-spatial-v1.1.0`)
- **Method**: Error-Level Analysis (JPEG re-compression delta across 9 spatial grid regions) + regularized logistic classifier (`ml/forgery/train.py`).
- **Measured Evaluation (Synthetic Benchmark, `N=160`, test `n=40`)**:
  - Accuracy: `1.0000`
  - Precision: `1.0000`
  - Recall: `1.0000`
  - F1: `1.0000`
  - False Positive Rate: `0.0000`
  - Confusion Matrix: `TP=20, TN=20, FP=0, FN=0`
- **Honest Limitations**: Real-world smartphone photos (WhatsApp re-compression, shadows, scanner creases, camera HDR) produce substantially higher false positives than clean synthetic patches. Real-world field benchmarking with diverse Indian document scans is required before tightening thresholds.
- **False-Positive Impact & Safeguards**:
  - Flagged uploads show an amber **"Check this"** badge with the exact region and reason (e.g., *"Compression error noticeably higher in bottom-right region"*).
  - Uploads are **still saved** and users can submit an **Appeal** directly to human reviewers (`/vault` → Appeal → `/admin/reviews`).

---

## 2. Remittance Fraud / Anomaly Detector (`iforest-remit-v1.0.0`)
- **Method**: `scikit-learn` `IsolationForest` (`n_estimators=150, contamination=0.06`) trained on `[amount_inr, hour_of_day, is_new_recipient, tx_count_24h]` (`ml/fraud/train.py`).
- **Measured Evaluation (Synthetic Benchmark, train `n=576`, test `n=224`)**:
  - Precision: `0.8421`
  - Recall: `1.0000`
  - F1: `0.9143`
  - False Positive Rate: `0.1042`
  - Confusion Matrix: `TP=80, TN=129, FP=15, FN=0`
- **Fairness / UX Impact**: A ~10.4% false-positive rate means roughly 1 in 10 unusual-but-legitimate large family transfers (e.g., medical emergencies) may be temporarily placed in `hold_for_review` with clear plain-language reasons. Always allow fast user confirmation / help-center override.

---

## 3. Multilingual OCR Field Extractor (`ocr-layout-v1.2.0`)
- **Method**: Tesseract OCR adapter (English, Hindi, Tamil, Telugu, Bengali, Marathi) with structured regex/layout parser fallback (`apps/api/app/ml/ocr.py`).
- **Measured Evaluation (`ml/ocr/eval.py`, `N=5` multilingual benchmark samples)**:
  - Document Type Accuracy: `0.8000` (`4/5`)
  - Field Extraction Recall: `0.9444` (`17/18` expected fields extracted)
- **Known Gap**: Handwritten Devanagari/Tamil/Telugu/Bengali/Marathi land records require fine-tuned PaddleOCR / Indic-OCR models; confidence scores are explicitly surfaced to the user so auto-filled fields can be edited.

---

## 4. Clause-Citing Contract Assistant (`contract-guard-v1.0.0`)
- **Method**: Swappable `LLMProvider` (local open-source Ollama optional; deterministic grounded rules default).
- **Safety Controls**:
  - Prompt-injection pattern sanitizer (`ignore previous instructions`, `system prompt`, `act as lawyer`, etc.).
  - Citation verifier stripping any clause ID not present in the source agreement.
  - Refuses binding legal advice (`should I sue`, `guarantee I win`, etc.) and appends localized disclaimer in all 6 languages.
  - PII redacted prior to any external/Ollama call.

---

## 5. Bias & Failure Modes
- **Rural Lighting / Cheap Camera Bias (Forgery & OCR)**: Low-resolution cameras, uneven shadow lighting, skewed folds, and WhatsApp re-compression disproportionately degrade OCR accuracy and elevate ELA false positives for rural/low-income users. *Mitigation*: Human review + appeal workflow; editable OCR fields; never block document saving.
- **Script & Dialect Gap (OCR)**: Indic scripts (Devanagari, Tamil, Telugu, Bengali, Marathi) and regional cursive handwriting underperform relative to printed English text until fine-tuned Indic OCR weights are integrated.
- **Emergency Transfer Bias (Remittance Fraud)**: Migrant workers sending unusually large sums during family medical or weather emergencies can trigger `IsolationForest` false positives (~10.4% FPR on synthetic test set). *Mitigation*: Explain exact reasons and allow rapid confirmation/override.
- **Synthetic Benchmark Over-optimism**: All reported v0.1.0 metrics come from small synthetic benchmarks — they measure pipeline correctness, **not** production accuracy.
