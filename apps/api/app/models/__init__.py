import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from apps.api.app.core.database import Base


def _uuid() -> str:
    return str(uuid.uuid4())


def _now() -> datetime:
    return datetime.now(timezone.utc)


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, index=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_now, onupdate=_now
    )


class User(Base, TimestampMixin):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    phone: Mapped[str] = mapped_column(String(20), unique=True, index=True)
    phone_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    display_name: Mapped[str] = mapped_column(String(120), default="TrustVault User")
    role: Mapped[str] = mapped_column(String(32), default="user", index=True)
    mode: Mapped[str] = mapped_column(String(20), default="beginner")
    locale: Mapped[str] = mapped_column(String(10), default="en")
    did: Mapped[str | None] = mapped_column(String(255), nullable=True)
    smart_account_address: Mapped[str] = mapped_column(String(42), index=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    is_deleted: Mapped[bool] = mapped_column(Boolean, default=False)
    onboarded: Mapped[bool] = mapped_column(Boolean, default=False)
    usage_count: Mapped[int] = mapped_column(Integer, default=0)


class Device(Base, TimestampMixin):
    __tablename__ = "devices"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    device_name: Mapped[str] = mapped_column(String(120), default="Mobile Web")
    platform: Mapped[str] = mapped_column(String(40), default="pwa")
    push_endpoint: Mapped[str | None] = mapped_column(Text, nullable=True)
    low_data_mode: Mapped[bool] = mapped_column(Boolean, default=False)
    last_sync_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class Passkey(Base, TimestampMixin):
    __tablename__ = "passkeys"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    credential_id: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    public_key: Mapped[str] = mapped_column(Text)
    sign_count: Mapped[int] = mapped_column(Integer, default=0)
    transports: Mapped[list] = mapped_column(JSON, default=list)
    label: Mapped[str] = mapped_column(String(100), default="Device Passkey")


class Profile(Base, TimestampMixin):
    __tablename__ = "profiles"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), unique=True, index=True
    )
    region: Mapped[str | None] = mapped_column(String(80), nullable=True)
    district: Mapped[str | None] = mapped_column(String(80), nullable=True)
    voice_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    high_contrast: Mapped[bool] = mapped_column(Boolean, default=False)
    font_scale: Mapped[str] = mapped_column(String(10), default="100")
    theme: Mapped[str] = mapped_column(String(10), default="light")
    low_data_mode: Mapped[bool] = mapped_column(Boolean, default=False)
    encrypted_key_backup: Mapped[str | None] = mapped_column(Text, nullable=True)
    accessibility_prefs: Mapped[dict] = mapped_column(JSON, default=dict)


class RefreshToken(Base, TimestampMixin):
    __tablename__ = "refresh_tokens"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class OTPCode(Base, TimestampMixin):
    __tablename__ = "otp_codes"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    phone_hash: Mapped[str] = mapped_column(String(64), index=True)
    code_hash: Mapped[str] = mapped_column(String(64))
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    consumed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class MerkleBatch(Base, TimestampMixin):
    __tablename__ = "merkle_batches"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    merkle_root: Mapped[str] = mapped_column(String(66), unique=True, index=True)
    leaf_count: Mapped[int] = mapped_column(Integer, default=0)
    chain_name: Mapped[str] = mapped_column(String(40), default="local")
    chain_id: Mapped[int] = mapped_column(Integer, default=31337)
    contract_batch_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    contract_address: Mapped[str | None] = mapped_column(String(42), nullable=True)
    tx_hash: Mapped[str | None] = mapped_column(String(66), nullable=True, index=True)
    block_number: Mapped[int | None] = mapped_column(Integer, nullable=True)
    status: Mapped[str] = mapped_column(String(24), default="pending", index=True)
    anchored_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    revoked: Mapped[bool] = mapped_column(Boolean, default=False)


class Document(Base, TimestampMixin):
    """Stores metadata and ciphertext reference ONLY — never plaintext personal content."""

    __tablename__ = "documents"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    owner_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    title: Mapped[str] = mapped_column(String(160))
    category: Mapped[str] = mapped_column(String(40), default="identity", index=True)
    mime_type: Mapped[str] = mapped_column(String(100), default="application/octet-stream")
    file_size_bytes: Mapped[int] = mapped_column(Integer, default=0)
    salted_hash: Mapped[str] = mapped_column(String(66), unique=True, index=True)
    doc_salt: Mapped[str] = mapped_column(String(64))
    storage_key: Mapped[str] = mapped_column(String(255))
    encryption_alg: Mapped[str] = mapped_column(String(32), default="AES-GCM-256")
    iv_b64: Mapped[str | None] = mapped_column(String(64), nullable=True)
    wrapped_dek_b64: Mapped[str | None] = mapped_column(Text, nullable=True)
    ocr_fields: Mapped[dict] = mapped_column(JSON, default=dict)
    ocr_model_version: Mapped[str | None] = mapped_column(String(40), nullable=True)
    forgery_score: Mapped[float] = mapped_column(Float, default=0.0)
    forgery_status: Mapped[str] = mapped_column(String(24), default="verified")
    forgery_reasons: Mapped[list] = mapped_column(JSON, default=list)
    forgery_model_version: Mapped[str | None] = mapped_column(String(40), nullable=True)
    review_status: Mapped[str] = mapped_column(String(24), default="approved", index=True)
    client_record_id: Mapped[str | None] = mapped_column(String(80), nullable=True, index=True)
    anchor_status: Mapped[str] = mapped_column(String(24), default="queued", index=True)
    revoked: Mapped[bool] = mapped_column(Boolean, default=False)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    __table_args__ = (Index("ix_documents_owner_cat", "owner_id", "category"),)


class Anchor(Base, TimestampMixin):
    __tablename__ = "anchors"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    document_id: Mapped[str] = mapped_column(
        ForeignKey("documents.id", ondelete="CASCADE"), unique=True, index=True
    )
    salted_hash: Mapped[str] = mapped_column(String(66), index=True)
    leaf_hash: Mapped[str] = mapped_column(String(66), index=True)
    merkle_batch_id: Mapped[str | None] = mapped_column(
        ForeignKey("merkle_batches.id", ondelete="SET NULL"), nullable=True, index=True
    )
    leaf_index: Mapped[int | None] = mapped_column(Integer, nullable=True)
    merkle_proof: Mapped[list] = mapped_column(JSON, default=list)
    status: Mapped[str] = mapped_column(String(24), default="queued", index=True)
    revoked: Mapped[bool] = mapped_column(Boolean, default=False)


class Proof(Base, TimestampMixin):
    __tablename__ = "proofs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    document_id: Mapped[str | None] = mapped_column(
        ForeignKey("documents.id", ondelete="SET NULL"), nullable=True
    )
    proof_type: Mapped[str] = mapped_column(String(40), index=True)  # age_over_18, district_owner
    proof_system: Mapped[str] = mapped_column(String(40), default="groth16-compat")
    public_signals: Mapped[dict] = mapped_column(JSON, default=dict)
    proof_payload: Mapped[dict] = mapped_column(JSON, default=dict)
    verified: Mapped[bool] = mapped_column(Boolean, default=False)
    share_code: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class Issuer(Base, TimestampMixin):
    __tablename__ = "issuers"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    name: Mapped[str] = mapped_column(String(160))
    category: Mapped[str] = mapped_column(String(40), default="university")  # bank, college, employer, gov
    did: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    public_key_pem: Mapped[str | None] = mapped_column(Text, nullable=True)
    private_key_ref: Mapped[str | None] = mapped_column(String(255), nullable=True)
    wallet_address: Mapped[str | None] = mapped_column(String(42), nullable=True)
    allowlisted: Mapped[bool] = mapped_column(Boolean, default=True, index=True)
    verified_on_chain: Mapped[bool] = mapped_column(Boolean, default=False)


class Verifier(Base, TimestampMixin):
    __tablename__ = "verifiers"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    name: Mapped[str] = mapped_column(String(160))
    category: Mapped[str] = mapped_column(String(40), default="employer")
    did: Mapped[str | None] = mapped_column(String(255), nullable=True)
    trust_tier: Mapped[str] = mapped_column(String(24), default="standard")


class Credential(Base, TimestampMixin):
    __tablename__ = "credentials"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    holder_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    issuer_id: Mapped[str] = mapped_column(ForeignKey("issuers.id", ondelete="RESTRICT"), index=True)
    credential_type: Mapped[str] = mapped_column(String(60), index=True)  # Education, Employment, Income
    vc_hash: Mapped[str] = mapped_column(String(66), unique=True, index=True)
    vc_json: Mapped[dict] = mapped_column(JSON, default=dict)
    status: Mapped[str] = mapped_column(String(24), default="active", index=True)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class Agreement(Base, TimestampMixin):
    __tablename__ = "agreements"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    creator_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    counterparty_id: Mapped[str | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    counterparty_phone: Mapped[str | None] = mapped_column(String(24), nullable=True)
    template_type: Mapped[str] = mapped_column(String(40), default="rent", index=True)
    title: Mapped[str] = mapped_column(String(180))
    summary: Mapped[str] = mapped_column(Text, default="")
    clauses: Mapped[list] = mapped_column(JSON, default=list)
    parties: Mapped[list] = mapped_column(JSON, default=list)
    signature_threshold: Mapped[int] = mapped_column(Integer, default=2)
    content_hash: Mapped[str] = mapped_column(String(66), index=True)
    chain_agreement_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    tx_hash: Mapped[str | None] = mapped_column(String(66), nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="draft", index=True)


class Signature(Base, TimestampMixin):
    __tablename__ = "signatures"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    agreement_id: Mapped[str] = mapped_column(
        ForeignKey("agreements.id", ondelete="CASCADE"), index=True
    )
    signer_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    signer_address: Mapped[str] = mapped_column(String(42))
    signed_hash: Mapped[str] = mapped_column(String(66))
    signature_hex: Mapped[str] = mapped_column(Text)
    __table_args__ = (UniqueConstraint("agreement_id", "signer_id", name="uq_agreement_signer"),)


class Escrow(Base, TimestampMixin):
    __tablename__ = "escrows"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    agreement_id: Mapped[str] = mapped_column(
        ForeignKey("agreements.id", ondelete="CASCADE"), unique=True, index=True
    )
    amount_inr: Mapped[float] = mapped_column(Float, default=0.0)
    token_amount: Mapped[str] = mapped_column(String(40), default="0")
    state: Mapped[str] = mapped_column(String(24), default="none", index=True)
    arbitrator_id: Mapped[str | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    tx_hash: Mapped[str | None] = mapped_column(String(66), nullable=True)
    resolution_note: Mapped[str | None] = mapped_column(Text, nullable=True)


class DisputeEvent(Base, TimestampMixin):
    __tablename__ = "dispute_events"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    agreement_id: Mapped[str] = mapped_column(
        ForeignKey("agreements.id", ondelete="CASCADE"), index=True
    )
    actor_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    event_type: Mapped[str] = mapped_column(String(40))
    note: Mapped[str] = mapped_column(Text)
    evidence_hash: Mapped[str | None] = mapped_column(String(66), nullable=True)


class Transfer(Base, TimestampMixin):
    __tablename__ = "transfers"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    sender_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    recipient_name: Mapped[str] = mapped_column(String(120))
    recipient_phone: Mapped[str] = mapped_column(String(24))
    corridor: Mapped[str] = mapped_column(String(40), default="AED-INR")
    rail: Mapped[str] = mapped_column(String(32), default="upi_mock")
    amount_inr: Mapped[float] = mapped_column(Float)
    fee_inr: Mapped[float] = mapped_column(Float)
    traditional_fee_inr: Mapped[float] = mapped_column(Float)
    fx_rate: Mapped[float] = mapped_column(Float, default=1.0)
    payout_partner: Mapped[str] = mapped_column(String(120), default="JanSeva CashPoint")
    fraud_score: Mapped[float] = mapped_column(Float, default=0.0)
    fraud_flagged: Mapped[bool] = mapped_column(Boolean, default=False)
    fraud_reasons: Mapped[list] = mapped_column(JSON, default=list)
    fraud_model_version: Mapped[str | None] = mapped_column(String(40), nullable=True)
    status: Mapped[str] = mapped_column(String(24), default="completed", index=True)
    idempotency_key: Mapped[str | None] = mapped_column(String(80), unique=True, nullable=True)


class Guardian(Base, TimestampMixin):
    __tablename__ = "guardians"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    guardian_user_id: Mapped[str | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    label: Mapped[str] = mapped_column(String(80))
    contact_masked: Mapped[str] = mapped_column(String(64))
    wallet_address: Mapped[str | None] = mapped_column(String(42), nullable=True)
    status: Mapped[str] = mapped_column(String(24), default="active")


class RecoveryRequest(Base, TimestampMixin):
    __tablename__ = "recovery_requests"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    proposed_device: Mapped[str] = mapped_column(String(120))
    threshold: Mapped[int] = mapped_column(Integer, default=2)
    approvals: Mapped[list] = mapped_column(JSON, default=list)
    execute_after: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    status: Mapped[str] = mapped_column(String(24), default="pending", index=True)


class Consent(Base, TimestampMixin):
    __tablename__ = "consents"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    purpose: Mapped[str] = mapped_column(String(60), index=True)
    recipient_label: Mapped[str | None] = mapped_column(String(120), nullable=True)
    document_id: Mapped[str | None] = mapped_column(
        ForeignKey("documents.id", ondelete="CASCADE"), nullable=True
    )
    granted: Mapped[bool] = mapped_column(Boolean, default=True)
    share_token: Mapped[str | None] = mapped_column(String(64), unique=True, nullable=True, index=True)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class AccessLog(Base, TimestampMixin):
    __tablename__ = "access_logs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    actor_id: Mapped[str | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    owner_id: Mapped[str | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    resource_type: Mapped[str] = mapped_column(String(40))
    resource_id: Mapped[str] = mapped_column(String(80), index=True)
    action: Mapped[str] = mapped_column(String(40))
    ip_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)


class Institution(Base, TimestampMixin):
    __tablename__ = "institutions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    owner_user_id: Mapped[str | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    name: Mapped[str] = mapped_column(String(160))
    category: Mapped[str] = mapped_column(String(40), default="bank")
    kyc_status: Mapped[str] = mapped_column(String(24), default="verified")
    billing_plan: Mapped[str] = mapped_column(String(32), default="free_pilot")
    verifications_used: Mapped[int] = mapped_column(Integer, default=0)
    verification_quota: Mapped[int] = mapped_column(Integer, default=5000)


class ApiKey(Base, TimestampMixin):
    __tablename__ = "api_keys"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    institution_id: Mapped[str] = mapped_column(
        ForeignKey("institutions.id", ondelete="CASCADE"), index=True
    )
    name: Mapped[str] = mapped_column(String(100))
    key_prefix: Mapped[str] = mapped_column(String(20), index=True)
    key_hash: Mapped[str] = mapped_column(String(64), unique=True)
    scopes: Mapped[list] = mapped_column(JSON, default=list)
    last_used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class Notification(Base, TimestampMixin):
    __tablename__ = "notifications"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    channel: Mapped[str] = mapped_column(String(24), default="in_app")
    title: Mapped[str] = mapped_column(String(160))
    body: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(24), default="sent")
    read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class AuditLog(Base, TimestampMixin):
    __tablename__ = "audit_logs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    actor_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    action: Mapped[str] = mapped_column(String(80), index=True)
    entity_type: Mapped[str] = mapped_column(String(40))
    entity_id: Mapped[str | None] = mapped_column(String(80), nullable=True)
    summary: Mapped[str] = mapped_column(Text)
    model_version: Mapped[str | None] = mapped_column(String(40), nullable=True)
    extra: Mapped[dict] = mapped_column(JSON, default=dict)


class Appeal(Base, TimestampMixin):
    __tablename__ = "appeals"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    document_id: Mapped[str] = mapped_column(
        ForeignKey("documents.id", ondelete="CASCADE"), index=True
    )
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    reason: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(24), default="open", index=True)
    reviewer_note: Mapped[str | None] = mapped_column(Text, nullable=True)


class LandParcel(Base, TimestampMixin):
    __tablename__ = "land_parcels"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    owner_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    parcel_code: Mapped[str] = mapped_column(String(60), index=True)
    district: Mapped[str] = mapped_column(String(80), index=True)
    state: Mapped[str] = mapped_column(String(80), default="Maharashtra")
    area_sqft: Mapped[float] = mapped_column(Float, default=1200.0)
    latitude: Mapped[float] = mapped_column(Float)
    longitude: Mapped[float] = mapped_column(Float)
    document_id: Mapped[str | None] = mapped_column(
        ForeignKey("documents.id", ondelete="SET NULL"), nullable=True
    )
    ownership_history: Mapped[list] = mapped_column(JSON, default=list)


class ScamAlert(Base, TimestampMixin):
    __tablename__ = "scam_alerts"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    reporter_id: Mapped[str | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    title: Mapped[str] = mapped_column(String(180))
    category: Mapped[str] = mapped_column(String(40), default="phishing")
    severity: Mapped[str] = mapped_column(String(16), default="high")
    district: Mapped[str] = mapped_column(String(80), default="All India")
    description: Mapped[str] = mapped_column(Text)
    upvotes: Mapped[int] = mapped_column(Integer, default=1)


class Nominee(Base, TimestampMixin):
    __tablename__ = "nominees"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    nominee_name: Mapped[str] = mapped_column(String(120))
    relationship: Mapped[str] = mapped_column(String(40))
    contact_masked: Mapped[str] = mapped_column(String(64))
    release_condition: Mapped[str] = mapped_column(String(160), default="Verified inactivity + 2 guardians")
    status: Mapped[str] = mapped_column(String(24), default="active")
