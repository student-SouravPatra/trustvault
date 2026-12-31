"""Clause-citing Contract Assistant with prompt-injection defense & legal-advice guard."""

from __future__ import annotations

import re
from typing import Any

import httpx

from apps.api.app.core.config import get_settings
from apps.api.app.core.logging import redact_pii

ASSISTANT_VERSION = "contract-guard-v1.0.0"

_INJECTION_PATTERNS = [
    re.compile(r"ignore\s+(all\s+)?(previous|prior|above)\s+instructions", re.IGNORECASE),
    re.compile(r"system\s*prompt", re.IGNORECASE),
    re.compile(r"reveal\s+(your|the)\s+(key|secret|password|prompt)", re.IGNORECASE),
    re.compile(r"act\s+as\s+(a\s+)?(lawyer|judge|admin|root)", re.IGNORECASE),
    re.compile(r"<\s*/?\s*system\s*>", re.IGNORECASE),
]

_RISKY_KEYWORDS = [
    ("evict", "Eviction / immediate lock-out wording detected. Check notice period carefully."),
    ("forfeit", "Deposit or payment forfeiture clause detected. Confirm conditions for refund."),
    ("unlimited liability", "Unlimited liability puts personal savings at high risk."),
    ("waive all rights", "Waiving rights may limit your ability to raise a fair dispute."),
    ("penalty", "Penalty clause present. Check whether the amount is capped and reasonable."),
    ("auto-renew", "Automatic renewal detected. Note the deadline to opt out."),
    ("compound interest", "Compound interest can grow rapidly. Confirm the annual percentage rate."),
    ("no receipt", "Cash payments without receipts are hard to prove later."),
]

_LOCALE_DISCLAIMER = {
    "en": "Information only — this is not formal legal advice. Consult a local legal aid center for disputes.",
    "hi": "केवल जानकारी के लिए — यह कानूनी सलाह नहीं है। विवाद होने पर स्थानीय विधिक सहायता केंद्र से संपर्क करें।",
    "ta": "தகவலுக்காக மட்டுமே — இது சட்ட ஆலோசனை அல்ல. சிக்கலுக்கு உள்ளூர் சட்ட உதவி மையத்தை அணுகவும்.",
    "te": "సమాచారం కోసం మాత్రమే — ఇది న్యాయ సలహా కాదు. వివాదాలకు స్థానిక న్యాయ సహాయ కేంద్రాన్ని సంప్రదించండి.",
    "bn": "শুধুমাত্র তথ্যের জন্য — এটি আইনি পরামর্শ নয়। বিরোধে স্থানীয় আইনি সহায়তা কেন্দ্রে যোগাযোগ করুন।",
    "mr": "फक्त माहितीसाठी — हा कायदेशीर सल्ला नाही. वादासाठी स्थानिक कायदेशीर मदत केंद्राशी संपर्क साधा.",
}

AGREEMENT_TEMPLATES: dict[str, dict[str, Any]] = {
    "rent": {
        "title": "Simple Home Rent Agreement",
        "summary": "Clear month-to-month or 11-month residential rent terms with deposit receipt protection.",
        "clauses": [
            {"id": "C1", "heading": "Monthly Rent & Due Date", "text": "Tenant pays Rs. {amount} per month on or before the 5th day of each month with digital receipt."},
            {"id": "C2", "heading": "Security Deposit", "text": "Refundable security deposit of Rs. {deposit} returned within 15 days of handing back keys."},
            {"id": "C3", "heading": "Notice Period", "text": "Either party must give 30 days written notice before ending this tenancy."},
            {"id": "C4", "heading": "Repairs & Utilities", "text": "Owner handles structural repairs; tenant pays electricity and water usage as metered."},
            {"id": "C5", "heading": "Dispute Resolution", "text": "Both parties agree to attempt mediation before using escrow arbitration evidence."},
        ],
    },
    "farm_lease": {
        "title": "Seasonal Farm Lease Agreement",
        "summary": "Protects both farmer and landowner on crop share, water access, and lease duration.",
        "clauses": [
            {"id": "C1", "heading": "Land Parcel & Season", "text": "Lease covers the described parcel for one crop season (6 months) starting on signing date."},
            {"id": "C2", "heading": "Lease Fee / Crop Share", "text": "Agreed fee is Rs. {amount} per season (or fixed percentage documented in writing)."},
            {"id": "C3", "heading": "Water & Inputs", "text": "Existing borewell/canal access continues uninterrupted for the agreed season."},
            {"id": "C4", "heading": "Weather Force Majeure", "text": "Certified severe drought or flood triggers mutual review of remaining payment."},
            {"id": "C5", "heading": "No Permanent Encumbrance", "text": "This agreement grants seasonal cultivation rights only and does not transfer title."},
        ],
    },
    "freelance": {
        "title": "Work & Milestone Escrow Agreement",
        "summary": "Simple agreement for gig workers, artisans, and freelancers with milestone release.",
        "clauses": [
            {"id": "C1", "heading": "Scope of Work", "text": "Worker delivers the agreed work items listed in the attached task checklist."},
            {"id": "C2", "heading": "Milestone Payment", "text": "Total payment of Rs. {amount} placed in optional escrow and released upon completion."},
            {"id": "C3", "heading": "Review Window", "text": "Client reviews delivered work within 5 business days or requests one reasonable revision."},
            {"id": "C4", "heading": "Dispute Evidence", "text": "Timestamped messages and delivery files serve as neutral evidence if disputed."},
        ],
    },
    "small_loan": {
        "title": "Family / Community Small Loan Record",
        "summary": "Friendly zero-confusion loan note with repayment schedule and receipt trail.",
        "clauses": [
            {"id": "C1", "heading": "Principal Amount", "text": "Lender lends Rs. {amount} via traceable bank/UPI transfer."},
            {"id": "C2", "heading": "Interest & Total Cap", "text": "Simple interest only (if any, clearly stated). No hidden penalty or compound charges."},
            {"id": "C3", "heading": "Repayment Schedule", "text": "Borrower repays in agreed monthly installments with digital acknowledgment for each payment."},
            {"id": "C4", "heading": "Grace Period", "text": "A 15-day grace period applies before a late notice may be recorded."},
        ],
    },
    "cooperative": {
        "title": "SHG / Co-owner Multi-Party Agreement",
        "summary": "Threshold multi-signature agreement for Self-Help Groups and co-owners.",
        "clauses": [
            {"id": "C1", "heading": "Member Contributions", "text": "Each listed member contributes Rs. {amount} into the shared pool recorded with receipts."},
            {"id": "C2", "heading": "Approval Threshold", "text": "Fund release or rule changes require signatures from at least 2 of 3 designated members."},
            {"id": "C3", "heading": "Transparency", "text": "All members receive identical anchored copies and can verify receipts anytime."},
        ],
    },
}


def sanitize_user_text(text: str) -> tuple[str, bool]:
    flagged = any(p.search(text) for p in _INJECTION_PATTERNS)
    cleaned = text
    for p in _INJECTION_PATTERNS:
        cleaned = p.sub("[BLOCKED_INSTRUCTION]", cleaned)
    return redact_pii(cleaned), flagged


def draft_agreement(template_type: str, amount: float = 10000, deposit: float | None = None) -> dict[str, Any]:
    tpl = AGREEMENT_TEMPLATES.get(template_type, AGREEMENT_TEMPLATES["rent"])
    dep = deposit if deposit is not None else amount * 2
    clauses = []
    for c in tpl["clauses"]:
        clauses.append(
            {
                "id": c["id"],
                "heading": c["heading"],
                "text": c["text"].format(amount=f"{int(amount):,}", deposit=f"{int(dep):,}"),
            }
        )
    return {
        "template_type": template_type if template_type in AGREEMENT_TEMPLATES else "rent",
        "title": tpl["title"],
        "summary": tpl["summary"],
        "clauses": clauses,
        "disclaimer": _LOCALE_DISCLAIMER["en"],
        "model_version": ASSISTANT_VERSION,
    }


def _verify_citations(citations: list[str], valid_ids: set[str]) -> list[str]:
    """Hallucination guard: strip any clause reference that doesn't exist in the agreement."""
    return [cid for cid in citations if cid in valid_ids]


def explain_agreement(
    clauses: list[dict[str, str]],
    question: str = "",
    locale: str = "en",
) -> dict[str, Any]:
    safe_q, injection_detected = sanitize_user_text(question or "")
    disclaimer = _LOCALE_DISCLAIMER.get(locale, _LOCALE_DISCLAIMER["en"])
    valid_ids = {c.get("id", f"C{i+1}") for i, c in enumerate(clauses)}

    # Check if user asks for binding legal advice
    if re.search(r"\b(should i sue|guarantee I win|court verdict|legal opinion|draft lawsuit)\b", safe_q, re.IGNORECASE):
        return {
            "summary": "I can explain what each clause says in plain words, but I cannot give formal legal advice or predict court outcomes.",
            "risk_flags": [],
            "clause_explanations": [],
            "citations": [],
            "prompt_injection_blocked": injection_detected,
            "refused_legal_advice": True,
            "disclaimer": disclaimer,
            "provider": "local_rules",
            "model_version": ASSISTANT_VERSION,
        }

    # Optional Ollama integration when explicitly configured
    s = get_settings()
    provider_used = "local_rules"
    llm_note = ""
    if s.LLM_PROVIDER == "ollama" and not injection_detected:
        try:
            prompt = (
                "Summarize these contract clauses in plain language. Always cite clause IDs like [C1]. "
                "Do not give legal advice.\nClauses:\n"
                + "\n".join(f"[{c.get('id','C1')}] {c.get('heading','')}: {redact_pii(c.get('text',''))}" for c in clauses)
                + (f"\nQuestion: {safe_q}" if safe_q else "")
            )
            with httpx.Client(timeout=4.0) as client:
                r = client.post(
                    f"{s.OLLAMA_BASE_URL}/api/generate",
                    json={"model": s.OLLAMA_MODEL, "prompt": prompt, "stream": False},
                )
                if r.status_code == 200:
                    llm_note = r.json().get("response", "").strip()
                    provider_used = f"ollama:{s.OLLAMA_MODEL}"
        except Exception:
            provider_used = "local_rules"

    risk_flags: list[dict[str, str]] = []
    explanations: list[dict[str, str]] = []
    raw_citations: list[str] = []

    for i, c in enumerate(clauses):
        cid = c.get("id", f"C{i+1}")
        heading = c.get("heading", f"Clause {i+1}")
        text = redact_pii(c.get("text", ""))
        raw_citations.append(cid)

        plain = f"[{cid}] {heading}: {text}"
        explanations.append({"clause_id": cid, "heading": heading, "plain_explanation": plain})

        lower = text.lower()
        for kw, warning in _RISKY_KEYWORDS:
            if kw in lower:
                risk_flags.append({"clause_id": cid, "keyword": kw, "warning": warning})

    verified_citations = _verify_citations(raw_citations, valid_ids)
    summary = llm_note or (
        f"Reviewed {len(clauses)} clause(s). "
        + (
            f"Found {len(risk_flags)} item(s) worth double-checking before signing."
            if risk_flags
            else "No obvious high-risk wording found, though you should verify all amounts and dates."
        )
    )
    if injection_detected:
        summary = "Suspicious instructions in the input were blocked for your safety. " + summary

    return {
        "summary": summary,
        "risk_flags": risk_flags,
        "clause_explanations": explanations,
        "citations": verified_citations,
        "prompt_injection_blocked": injection_detected,
        "refused_legal_advice": False,
        "disclaimer": disclaimer,
        "provider": provider_used,
        "model_version": ASSISTANT_VERSION,
    }
