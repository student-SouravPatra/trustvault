"""Idempotent database seed script: users in all 3 modes, 20 docs, 5 agreements, 3 issuers, P1/P2 data."""

from __future__ import annotations

import hashlib
import secrets
from datetime import timedelta

from sqlalchemy.orm import Session

from apps.api.app.api.anchor import run_merkle_batch
from apps.api.app.chain.merkle import make_leaf, make_salted_hash
from apps.api.app.core.database import SessionLocal, init_db
from apps.api.app.core.security import derive_smart_account_address, hash_value, utcnow
from apps.api.app.identity.did_vc import generate_did_key, issue_verifiable_credential
from apps.api.app.ml.assistant import draft_agreement
from apps.api.app.models import (
    Agreement,
    Anchor,
    Consent,
    Credential,
    DisputeEvent,
    Document,
    Escrow,
    Guardian,
    Institution,
    Issuer,
    LandParcel,
    Nominee,
    Profile,
    ScamAlert,
    Signature,
    Transfer,
    User,
)
from apps.api.app.services.audit import log_audit, notify_user


def seed_database(db: Session) -> dict:
    if db.query(User).count() > 0:
        return {"status": "already_seeded"}

    # --- 1. Sample users covering all 3 modes + roles ---
    users_spec = [
        ("+919876500001", "Asha Devi", "user", "beginner", "hi", "Satara"),
        ("+919876500002", "Ravi Kumar", "user", "intermediate", "en", "Pune"),
        ("+919876500003", "Meera Nair", "ngo_admin", "pro", "en", "Madurai"),
        ("+919876500004", "Arjun Das", "admin", "pro", "bn", "Kolkata"),
    ]
    users: list[User] = []
    for phone, name, role, mode, locale, district in users_spec:
        did, _, _ = generate_did_key()
        u = User(
            phone=phone,
            phone_hash=hash_value(phone),
            display_name=name,
            role=role,
            mode=mode,
            locale=locale,
            did=did,
            smart_account_address="0x" + "0" * 40,
            onboarded=True,
            usage_count=2 if mode == "beginner" else (8 if mode == "intermediate" else 22),
        )
        db.add(u)
        db.flush()
        u.smart_account_address = derive_smart_account_address(u.id)
        db.add(Profile(user_id=u.id, district=district, region="India", voice_enabled=True))
        db.add(Consent(user_id=u.id, purpose="dpdp_terms", granted=True))
        users.append(u)

    asha, ravi, meera, admin = users

    # --- 2. Three trusted issuers ---
    issuers_spec = [
        ("Pune State University", "university"),
        ("JanSeva Cooperative Bank", "bank"),
        ("Bharat Skills Employer Network", "employer"),
    ]
    issuers: list[Issuer] = []
    for name, cat in issuers_spec:
        did, priv_pem, pub_pem = generate_did_key()
        iss = Issuer(
            name=name,
            category=cat,
            did=did,
            public_key_pem=pub_pem,
            private_key_ref=priv_pem,
            wallet_address=derive_smart_account_address(did),
            allowlisted=True,
            verified_on_chain=True,
        )
        db.add(iss)
        db.flush()
        issuers.append(iss)

    # Issue sample W3C Verifiable Credentials
    for holder, iss, ctype, claims in [
        (ravi, issuers[0], "Education", {"degree": "B.Tech Civil", "graduationYear": 2022}),
        (ravi, issuers[1], "Income", {"annualBandINR": "Rs. 3.2L - 4.8L", "status": "verified"}),
        (asha, issuers[2], "Employment", {"role": "SHG Handicraft Lead", "status": "active"}),
    ]:
        vc, vc_hash = issue_verifiable_credential(
            issuer_did=iss.did,
            issuer_name=iss.name,
            issuer_private_key_pem=iss.private_key_ref or "",
            holder_did=holder.did or "",
            credential_type=ctype,
            claims=claims,
        )
        db.add(
            Credential(
                holder_id=holder.id,
                issuer_id=iss.id,
                credential_type=ctype,
                vc_hash=vc_hash,
                vc_json=vc,
                status="active",
            )
        )

    # --- 3. Exactly 20 sample encrypted documents ---
    doc_titles = [
        ("Satara Farm Land 7/12 Extract", "property", asha),
        ("Family Ration Card Copy", "identity", asha),
        ("Health Insurance Policy Card", "identity", asha),
        ("SHG Savings Passbook Scan", "finance", asha),
        ("Birth Certificate - Son", "identity", asha),
        ("Home Rent Agreement 2026", "agreement", ravi),
        ("B.Tech Degree Certificate", "certificate", ravi),
        ("Employer Experience Letter", "certificate", ravi),
        ("Income Certificate (Tehsildar)", "finance", ravi),
        ("Bike Registration RC", "property", ravi),
        ("Deposit Receipt - Flat 2B", "finance", ravi),
        ("Electricity Bill Address Proof", "identity", ravi),
        ("PAN Masked Reference", "identity", ravi),
        ("Freelance Design Invoice #12", "finance", ravi),
        ("Cooperative Loan Closure NOC", "finance", ravi),
        ("Pune Plot Survey Deed GAT-45", "property", meera),
        ("NGO Registration Certificate", "certificate", meera),
        ("Audit Summary FY2025", "finance", meera),
        ("Volunteer Training Credential", "certificate", meera),
        ("Community Hall Lease Deed", "property", admin),
    ]
    created_docs: list[Document] = []
    for idx, (title, cat, owner) in enumerate(doc_titles):
        salt = secrets.token_hex(16)
        salted_hash = make_salted_hash(f"seed-ciphertext-{idx}-{title}".encode("utf-8"), salt)
        is_flagged = idx == 10  # One amber demo record for human-review showcase
        doc = Document(
            owner_id=owner.id,
            title=title,
            category=cat,
            mime_type="application/pdf" if idx % 2 == 0 else "image/jpeg",
            file_size_bytes=48_000 + idx * 7_500,
            salted_hash=salted_hash,
            doc_salt=salt,
            storage_key=f"{owner.id}/seed-{idx}.enc",
            encryption_alg="AES-GCM-256",
            ocr_fields={"detected_document_type": cat, "seed_index": idx + 1},
            ocr_model_version="ocr-layout-v1.2.0",
            forgery_score=0.58 if is_flagged else round(0.06 + (idx % 5) * 0.04, 2),
            forgery_status="check_this" if is_flagged else "verified",
            forgery_reasons=(
                ["Compression error elevated in bottom-right region (1.8x average). Flagged for human review."]
                if is_flagged
                else ["Uniform compression profile across all 9 document regions."]
            ),
            forgery_model_version="ela-spatial-v1.1.0",
            review_status="needs_review" if is_flagged else "approved",
            anchor_status="queued",
        )
        db.add(doc)
        db.flush()
        db.add(Anchor(document_id=doc.id, salted_hash=salted_hash, leaf_hash=make_leaf(salted_hash), status="queued"))
        created_docs.append(doc)

    # Anchor first batch into Merkle tree
    db.commit()
    run_merkle_batch(db, actor_id=admin.id)

    # --- 4. Exactly 5 sample agreements ---
    ag_specs = [
        ("rent", "Pune Flat 2B Rent Agreement", 12000, ravi, asha, "active", True),
        ("farm_lease", "Kharif Season Farm Lease", 25000, asha, ravi, "active", False),
        ("freelance", "Handloom Website Milestone", 18000, ravi, meera, "pending_signature", True),
        ("small_loan", "Emergency Family Loan Record", 15000, asha, ravi, "completed", False),
        ("cooperative", "SHG Tool Pool Co-Ownership", 30000, meera, asha, "pending_signature", True),
    ]
    for tpl, title, amt, creator, counter, status, with_escrow in ag_specs:
        d = draft_agreement(tpl, amount=amt)
        chash = "0x" + hashlib.sha256(f"{title}:{amt}".encode()).hexdigest()
        ag = Agreement(
            creator_id=creator.id,
            counterparty_id=counter.id,
            counterparty_phone=counter.phone,
            template_type=tpl,
            title=title,
            summary=d["summary"],
            clauses=d["clauses"],
            parties=[creator.display_name, counter.display_name],
            signature_threshold=2,
            content_hash=chash,
            tx_hash="0x" + hashlib.sha256(f"tx:{chash}".encode()).hexdigest(),
            status=status,
        )
        db.add(ag)
        db.flush()
        db.add(Signature(agreement_id=ag.id, signer_id=creator.id, signer_address=creator.smart_account_address, signed_hash=chash, signature_hex="0x" + hashlib.sha256(f"s1:{chash}".encode()).hexdigest()))
        if status in ("active", "completed"):
            db.add(Signature(agreement_id=ag.id, signer_id=counter.id, signer_address=counter.smart_account_address, signed_hash=chash, signature_hex="0x" + hashlib.sha256(f"s2:{chash}".encode()).hexdigest()))
        if with_escrow:
            db.add(Escrow(agreement_id=ag.id, amount_inr=amt, state="funded" if status == "active" else "none"))
        db.add(DisputeEvent(agreement_id=ag.id, actor_id=creator.id, event_type="created", note=f"Created {tpl} agreement.", evidence_hash=chash))

    # --- 5. Guardians, Transfers, Institution, Land, Scam Alerts, Nominee ---
    db.add_all([
        Guardian(user_id=asha.id, label="Brother (Ramesh)", contact_masked="+91****210", status="active"),
        Guardian(user_id=asha.id, label="JanSeva Desk Satara", contact_masked="+91****881", status="active"),
        Guardian(user_id=ravi.id, label="Mother (Sunita)", contact_masked="+91****445", status="active"),
        Guardian(user_id=ravi.id, label="College Friend (Vikram)", contact_masked="+91****990", status="active"),
    ])
    db.add_all([
        Transfer(sender_id=ravi.id, recipient_name="Sunita Devi", recipient_phone="+919822112233", corridor="AED-INR", rail="upi_mock", amount_inr=22850, fee_inr=251.35, traditional_fee_inr=1256.75, fx_rate=22.85, payout_partner="JanSeva Cooperative Center", fraud_score=0.14, fraud_flagged=False, fraud_reasons=["Matches normal remittance pattern."], status="completed"),
        Transfer(sender_id=ravi.id, recipient_name="Kishore Patel", recipient_phone="+919844556677", corridor="USD-INR", rail="stablecoin_mock", amount_inr=42050, fee_inr=336.4, traditional_fee_inr=2607.1, fx_rate=84.10, payout_partner="India Post Payments Desk", fraud_score=0.22, fraud_flagged=False, fraud_reasons=["Matches normal remittance pattern."], status="completed"),
    ])
    db.add(Institution(owner_user_id=meera.id, name="JanSeva Microfinance Cooperative", category="lender", kyc_status="verified", billing_plan="free_pilot", verifications_used=42, verification_quota=5000))
    db.add(LandParcel(owner_id=asha.id, parcel_code="GAT-45/2B", district="Satara", state="Maharashtra", area_sqft=4356, latitude=17.6805, longitude=74.0183, document_id=created_docs[0].id, ownership_history=[{"year": 2004, "owner": "Family Elder", "event": "Registered Revenue Record"}, {"year": 2021, "owner": "Asha Devi", "event": "Mutated Title Deed"}, {"year": 2026, "owner": "Asha Devi", "event": "Anchored in TrustVault"}]))
    db.add_all([
        ScamAlert(reporter_id=meera.id, title="Fake 'PM Kisan KYC Expired' SMS Link", category="phishing", severity="high", district="All India", description="Messages claiming your subsidy will stop unless you install an APK file. Never install APKs from SMS."),
        ScamAlert(reporter_id=admin.id, title="'Digital Arrest' Impersonation Calls", category="impersonation", severity="high", district="All India", description="Scammers pretend to be police or customs on video calls. Hang up and call 1930."),
        ScamAlert(reporter_id=ravi.id, title="Forged Rent Receipt Broker Scheme", category="document_fraud", severity="medium", district="Pune", description="Always scan the TrustVault QR code before paying advance rental deposits."),
    ])
    db.add(Nominee(user_id=asha.id, nominee_name="Rohit Patil (Son)", relationship="Son", contact_masked="+91****332", release_condition="Verified inactivity (90 days) + 2 trusted contacts"))
    notify_user(db, user_id=asha.id, title="Welcome to TrustVault", body="Your Satara land record is safely saved and sealed.")
    notify_user(db, user_id=ravi.id, title="Degree credential ready", body="Pune State University issued your B.Tech credential.")
    log_audit(db, action="system.seed_complete", entity_type="system", actor_id=admin.id, summary="Seeded 4 users, 3 issuers, 20 documents, 5 agreements")
    db.commit()
    return {"status": "seeded", "users": 4, "documents": 20, "agreements": 5, "issuers": 3, "demo_login_note": "Use phone +919876500001 (Beginner), +919876500002 (Intermediate), or +919876500003 (Pro) with OTP 123456"}


if __name__ == "__main__":
    init_db()
    session = SessionLocal()
    try:
        print(seed_database(session))
    finally:
        session.close()
