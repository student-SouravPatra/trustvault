"""ML/AI router: OCR, forgery pre-check, clause-citing contract assistant, scam checker."""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, File, Form, UploadFile
from pydantic import BaseModel

from apps.api.app.ml.assistant import draft_agreement, explain_agreement
from apps.api.app.ml.forgery import analyze_document_integrity
from apps.api.app.ml.ocr import run_ocr
from apps.api.app.ml.scam import check_scam_message

router = APIRouter(prefix="/ml", tags=["ml-ai"])


class AssistantExplainIn(BaseModel):
    clauses: list[dict[str, str]]
    question: str = ""
    locale: str = "en"


class AssistantDraftIn(BaseModel):
    template_type: str = "rent"
    amount_inr: float = 10000.0
    deposit_inr: Optional[float] = None


class ScamCheckIn(BaseModel):
    text: str


@router.post("/ocr")
async def ocr_endpoint(
    hint_text: str = Form(""),
    category: str = Form("general"),
    locale: str = Form("en"),
    file: Optional[UploadFile] = File(None),
):
    raw = await file.read() if file else None
    return run_ocr(
        filename=file.filename if file else "",
        hint_text=hint_text,
        image_bytes=raw,
        category=category,
        locale=locale,
    )


@router.post("/forgery-check")
async def forgery_check_endpoint(file: UploadFile = File(...)):
    raw = await file.read()
    return analyze_document_integrity(raw, filename=file.filename or "")


@router.post("/assistant/explain")
def assistant_explain_endpoint(body: AssistantExplainIn):
    return explain_agreement(body.clauses, question=body.question, locale=body.locale)


@router.post("/assistant/draft")
def assistant_draft_endpoint(body: AssistantDraftIn):
    return draft_agreement(body.template_type, amount=body.amount_inr, deposit=body.deposit_inr)


@router.post("/scam-check")
def scam_check_endpoint(body: ScamCheckIn):
    return check_scam_message(body.text)
