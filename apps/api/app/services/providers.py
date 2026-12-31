"""Swappable external provider interfaces (OTP, SMS, Remittance Rail) with safe local mocks."""

from __future__ import annotations

import secrets
from abc import ABC, abstractmethod
from dataclasses import dataclass

from apps.api.app.core.logging import configure_logging

logger = configure_logging()


class OTPProvider(ABC):
    @abstractmethod
    def send_otp(self, phone: str, code: str) -> dict:
        ...


class MockOTPProvider(OTPProvider):
    """Deterministic dev OTP provider (never sends real SMS or incurs cost)."""

    def send_otp(self, phone: str, code: str) -> dict:
        logger.info("MOCK OTP dispatched to %s", phone)
        return {"provider": "mock", "delivered": True, "dev_code_hint": code}


class SMSProvider(ABC):
    @abstractmethod
    def send_sms(self, phone: str, message: str) -> dict:
        ...


class MockSMSProvider(SMSProvider):
    def send_sms(self, phone: str, message: str) -> dict:
        logger.info("MOCK SMS queued to %s: %s", phone, message[:60])
        return {"provider": "mock_sms", "delivered": True, "message_id": secrets.token_hex(6)}


@dataclass
class RemittanceQuote:
    corridor: str
    rail: str
    amount_source: float
    source_currency: str
    fx_rate: float
    amount_inr: float
    fee_inr: float
    traditional_fee_inr: float
    savings_inr: float
    eta_minutes: int


CASH_OUT_PARTNERS = [
    {
        "id": "partner-1",
        "name": "JanSeva Cooperative Center",
        "type": "Cooperative",
        "fee_inr": 10,
        "hours": "08:00 - 20:00",
        "districts": ["Pune", "Nashik", "Satara", "Lucknow"],
    },
    {
        "id": "partner-2",
        "name": "Gramin Kirana CashPoint",
        "type": "Local Merchant",
        "fee_inr": 15,
        "hours": "07:00 - 22:00",
        "districts": ["Patna", "Varanasi", "Madurai", "Howrah"],
    },
    {
        "id": "partner-3",
        "name": "India Post Payments Desk",
        "type": "Postal Network",
        "fee_inr": 0,
        "hours": "09:30 - 17:30",
        "districts": ["All India"],
    },
]

_CORRIDOR_RATES: dict[str, tuple[str, float, float]] = {
    "AED-INR": ("AED", 22.85, 0.055),
    "SAR-INR": ("SAR", 22.38, 0.058),
    "USD-INR": ("USD", 84.10, 0.062),
    "GBP-INR": ("GBP", 106.40, 0.060),
    "SGD-INR": ("SGD", 62.50, 0.052),
    "INR-INR": ("INR", 1.00, 0.015),
}


class RemittanceRailProvider(ABC):
    @abstractmethod
    def quote(self, corridor: str, amount_source: float, rail: str) -> RemittanceQuote:
        ...


class MockRemittanceProvider(RemittanceRailProvider):
    def quote(self, corridor: str, amount_source: float, rail: str = "upi_mock") -> RemittanceQuote:
        key = corridor if corridor in _CORRIDOR_RATES else "AED-INR"
        src_ccy, fx_rate, trad_pct = _CORRIDOR_RATES[key]
        amount_inr = round(amount_source * fx_rate, 2)
        our_pct = 0.008 if rail == "stablecoin_mock" else 0.011
        fee_inr = round(max(12.0, amount_inr * our_pct), 2)
        traditional_fee_inr = round(max(180.0, amount_inr * trad_pct), 2)
        return RemittanceQuote(
            corridor=key,
            rail=rail,
            amount_source=amount_source,
            source_currency=src_ccy,
            fx_rate=fx_rate,
            amount_inr=amount_inr,
            fee_inr=fee_inr,
            traditional_fee_inr=traditional_fee_inr,
            savings_inr=round(max(0.0, traditional_fee_inr - fee_inr), 2),
            eta_minutes=4 if rail == "stablecoin_mock" else 8,
        )


def get_otp_provider() -> OTPProvider:
    return MockOTPProvider()


def get_sms_provider() -> SMSProvider:
    return MockSMSProvider()


def get_remittance_provider() -> RemittanceRailProvider:
    return MockRemittanceProvider()
