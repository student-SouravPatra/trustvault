"""Document Intelligence & Multilingual Field Extractor (OCR adapter + layout parser)."""

from __future__ import annotations

import io
import re
import shutil
from typing import Any

OCR_MODEL_VERSION = "ocr-layout-v1.2.0"

_PATTERNS = {
    "date": re.compile(r"\b(\d{1,2}[/\-]\d{1,2}[/\-]\d{2,4}|\d{4}[/\-]\d{2}[/\-]\d{2})\b"),
    "amount_inr": re.compile(r"(?:Rs\.?|INR|₹)\s*([0-9][0-9,]*(?:\.\d{1,2})?)", re.IGNORECASE),
    "survey_no": re.compile(r"(?:survey|plot|khasra|gat)\s*(?:no\.?|number|#)?\s*[:\-]?\s*([A-Z0-9/\-]{1,20})", re.IGNORECASE),
    "district": re.compile(r"(?:district|dist\.?|जिला|மாவட்டம்)\s*[:\-]?\s*([A-Za-z\s]{3,32})", re.IGNORECASE),
    "doc_id": re.compile(r"(?:cert(?:ificate)?|reg(?:istration)?|deed)\s*(?:no\.?|id|#)\s*[:\-]?\s*([A-Z0-9/\-]{4,28})", re.IGNORECASE),
    "pincode": re.compile(r"\b([1-9]\d{5})\b"),
    "holder_name": re.compile(r"(?:name|tenant|owner|awarded to|mr\.?|mrs\.?|ms\.?)\s*[:\-]?\s*([A-Z][a-z]+(?:\s+[A-Z][a-z]+){0,2})"),
}


def _try_tesseract(image_bytes: bytes, locale: str = "en") -> str | None:
    if shutil.which("tesseract") is None:
        return None
    try:
        import pytesseract
        from PIL import Image

        lang_map = {
            "en": "eng",
            "hi": "hin+eng",
            "ta": "tam+eng",
            "te": "tel+eng",
            "bn": "ben+eng",
            "mr": "mar+eng",
        }
        img = Image.open(io.BytesIO(image_bytes))
        return pytesseract.image_to_string(img, lang=lang_map.get(locale, "eng"))
    except Exception:
        return None


def extract_fields_from_text(text: str, category: str = "general") -> dict[str, Any]:
    fields: dict[str, Any] = {}
    if not text:
        return fields

    for key, pat in _PATTERNS.items():
        match = pat.search(text)
        if match:
            fields[key] = match.group(1).strip().replace("\n", " ")

    lowered = text.lower()
    if any(k in lowered for k in ("rent", "lease", "landlord", "tenant", "किराया")):
        detected_type = "rent_agreement"
    elif any(k in lowered for k in ("survey", "khasra", "deed", "plot", "acre", "land")):
        detected_type = "land_record"
    elif any(k in lowered for k in ("university", "degree", "certificate", "b.sc", "b.tech", "passed")):
        detected_type = "certificate"
    elif any(k in lowered for k in ("income", "salary", "annual", "tehsildar")):
        detected_type = "income_proof"
    else:
        detected_type = category

    fields["detected_document_type"] = detected_type
    fields["text_length"] = len(text)
    return fields


def run_ocr(
    *,
    filename: str = "",
    hint_text: str = "",
    image_bytes: bytes | None = None,
    category: str = "general",
    locale: str = "en",
) -> dict[str, Any]:
    raw_text = hint_text.strip()
    engine = "structured_fallback"

    if image_bytes and not raw_text:
        tess = _try_tesseract(image_bytes, locale=locale)
        if tess and tess.strip():
            raw_text = tess.strip()
            engine = "tesseract"
        else:
            # Safe filename/header inspection fallback when native OCR binary is unavailable
            raw_text = filename.replace("_", " ").replace("-", " ")
            engine = "layout_metadata_fallback"

    extracted = extract_fields_from_text(raw_text, category=category)
    confidence = 0.86 if engine == "tesseract" else (0.74 if hint_text.strip() else 0.52)

    return {
        "engine": engine,
        "model_version": OCR_MODEL_VERSION,
        "locale": locale,
        "confidence": confidence,
        "raw_text_preview": raw_text[:400],
        "fields": extracted,
    }
