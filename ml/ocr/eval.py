"""Evaluate TrustVault structured OCR field extractor across document types."""

from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))
from apps.api.app.ml.ocr import extract_fields_from_text  # noqa: E402

BENCHMARK = [
    ("Rent Agreement Name: Rajesh Kumar Rent Rs. 12,000 Date: 01/04/2026 District: Pune 411001", "rent_agreement", ["holder_name", "amount_inr", "date", "district", "pincode"]),
    ("Land Deed Survey No: GAT-45/2 District: Satara Area 2400 sqft Date: 12/01/2025", "land_record", ["survey_no", "district", "date"]),
    ("University Degree Certificate No: MU/2024/8891 Awarded to: Priya Sharma Date: 15/06/2024", "certificate", ["doc_id", "date"]),
    ("Tehsildar Income Certificate Annual Rs. 2,40,000 District: Madurai 625001 Date: 05/03/2026", "income_proof", ["amount_inr", "district", "pincode", "date"]),
    ("किराया समझौता Rent Rs. 8,500 Date: 10/05/2026 District: Varanasi 221001", "rent_agreement", ["amount_inr", "date", "district", "pincode"]),
]


def main() -> None:
    type_correct = 0
    fields_hit = 0
    fields_total = 0

    for text, expected_type, expected_keys in BENCHMARK:
        out = extract_fields_from_text(text)
        if out.get("detected_document_type") == expected_type:
            type_correct += 1
        for k in expected_keys:
            fields_total += 1
            if k in out:
                fields_hit += 1

    metrics = {
        "model_version": "ocr-layout-v1.2.0",
        "samples": len(BENCHMARK),
        "doc_type_accuracy": round(type_correct / len(BENCHMARK), 4),
        "field_recall": round(fields_hit / max(1, fields_total), 4),
        "fields_extracted": fields_hit,
        "fields_expected": fields_total,
    }
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
