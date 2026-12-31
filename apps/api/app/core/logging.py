import logging
import re
from typing import Any

# Patterns for India-specific and global PII redaction in logs
_PII_PATTERNS = [
    (re.compile(r"\b\d{4}\s?\d{4}\s?\d{4}\b"), "[REDACTED_AADHAAR]"),
    (re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b"), "[REDACTED_PAN]"),
    (re.compile(r"(?:\+91[\-\s]?)?[6-9]\d{9}\b"), "[REDACTED_PHONE]"),
    (re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}"), "[REDACTED_EMAIL]"),
    (re.compile(r"\b\d{9,18}\b"), "[REDACTED_ACCOUNT]"),
]


def redact_pii(text: str) -> str:
    """Mask sensitive personal identifiers before writing to logs or AI prompts."""
    if not text:
        return text
    result = str(text)
    for pattern, replacement in _PII_PATTERNS:
        result = pattern.sub(replacement, result)
    return result


class PIIRedactionFilter(logging.Filter):
    """Logging filter that guarantees PII is masked from all emitted log records."""

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.msg, str):
            record.msg = redact_pii(record.msg)
        if record.args:
            if isinstance(record.args, tuple):
                record.args = tuple(redact_pii(a) if isinstance(a, str) else a for a in record.args)
            elif isinstance(record.args, dict):
                record.args = {
                    k: redact_pii(v) if isinstance(v, str) else v for k, v in record.args.items()
                }
        return True


def configure_logging(level: int = logging.INFO) -> logging.Logger:
    logger = logging.getLogger("trustvault")
    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(
            logging.Formatter("%(asctime)s | %(levelname)s | %(name)s | %(message)s")
        )
        handler.addFilter(PIIRedactionFilter())
        logger.addHandler(handler)
    logger.setLevel(level)
    return logger


def safe_log_dict(data: dict[str, Any]) -> dict[str, Any]:
    sensitive_keys = {"password", "secret", "token", "otp", "api_key", "private_key", "ciphertext"}
    out: dict[str, Any] = {}
    for k, v in data.items():
        if k.lower() in sensitive_keys:
            out[k] = "[REDACTED]"
        elif isinstance(v, str):
            out[k] = redact_pii(v)
        else:
            out[k] = v
    return out
