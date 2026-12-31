"""Community scam-alert heuristic checker for suspicious SMS/WhatsApp/documents."""

from __future__ import annotations

import re

from apps.api.app.core.logging import redact_pii

_SCAM_RULES = [
    (re.compile(r"\b(otp|one time password|share pin|cvv)\b", re.IGNORECASE), 0.35, "Asks for OTP, PIN, or CVV — real officials never ask for these."),
    (re.compile(r"\b(kyc.{0,15}(expired|blocked|suspend)|account.{0,15}block)\b", re.IGNORECASE), 0.30, "Creates fake urgency claiming your KYC/bank account will be blocked."),
    (re.compile(r"\b(lottery|prize|winner|claim.{0,10}cash|reward)\b", re.IGNORECASE), 0.30, "Promises unexpected lottery or cash prizes."),
    (re.compile(r"(http://|bit\.ly|tinyurl|apk\b|\.xyz\b)", re.IGNORECASE), 0.25, "Contains shortened, insecure, or suspicious download link."),
    (re.compile(r"\b(pay.{0,12}(processing|release|customs).{0,10}fee)\b", re.IGNORECASE), 0.30, "Asks for upfront fee to release money or benefits."),
    (re.compile(r"\b(digital arrest|police warrant|cbi|income tax raid)\b", re.IGNORECASE), 0.40, "Uses impersonation/threat tactics ('digital arrest' is a known scam)."),
]


def check_scam_message(text: str) -> dict:
    safe_text = redact_pii(text or "")
    score = 0.05
    reasons: list[str] = []

    for pat, weight, explanation in _SCAM_RULES:
        if pat.search(safe_text):
            score += weight
            reasons.append(explanation)

    score = min(0.99, round(score, 2))
    if score >= 0.6:
        verdict = "high_risk"
        advice = "Do NOT click links, send money, or share OTPs. Block sender and verify through an official office."
    elif score >= 0.3:
        verdict = "caution"
        advice = "Double-check with a trusted family member or official helpline (1930 Cyber Crime helpline in India) before acting."
    else:
        verdict = "low_risk"
        advice = "No common scam patterns detected, but always avoid sharing passwords or OTPs."
        reasons.append("No urgency, OTP request, or suspicious link patterns matched.")

    return {
        "risk_score": score,
        "verdict": verdict,
        "reasons": reasons,
        "advice": advice,
        "model_version": "scam-guard-v1.0.0",
    }
