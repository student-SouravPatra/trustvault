"""Offline verification harness for TrustVault (runs with stdlib + PIL + numpy + sklearn)."""

from __future__ import annotations

import io
import json
import os
import pathlib
import py_compile
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
os.chdir(ROOT)
sys.path.insert(0, str(ROOT))


def main() -> None:
    # 1. Compile all Python files
    py_files = sorted(
        list(pathlib.Path("apps/api").rglob("*.py"))
        + list(pathlib.Path("ml").rglob("*.py"))
        + list(pathlib.Path("scripts").rglob("*.py"))
    )
    for p in py_files:
        py_compile.compile(str(p), doraise=True)
    print(f"[OK] Python py_compile passed: {len(py_files)} files")

    # 2. Validate JSON files & i18n key parity across all 6 languages
    en = json.loads(pathlib.Path("apps/web/messages/en.json").read_text(encoding="utf-8"))
    en_keys = set(en.keys())
    for loc in ["en", "hi", "ta", "te", "bn", "mr"]:
        data = json.loads(pathlib.Path(f"apps/web/messages/{loc}.json").read_text(encoding="utf-8"))
        missing = en_keys - set(data.keys())
        extra = set(data.keys()) - en_keys
        assert not missing and not extra, f"{loc} mismatch: missing={missing} extra={extra}"
    print(f"[OK] i18n parity passed: 6 locales x {len(en_keys)} keys each")

    for jf in [
        "apps/web/package.json",
        "apps/web/tsconfig.json",
        "apps/web/public/manifest.webmanifest",
        "packages/shared-types/package.json",
        "ml/forgery/artifacts/forgery_weights.json",
        "ml/forgery/artifacts/metrics.json",
        "ml/fraud/artifacts/metrics.json",
    ]:
        json.loads(pathlib.Path(jf).read_text(encoding="utf-8"))
    print("[OK] All config & ML artifact JSON files valid")

    # 3. Core crypto/Merkle/PII/ML unit assertions
    from apps.api.app.chain.merkle import build_merkle_tree, make_leaf, verify_merkle_proof
    from apps.api.app.core.logging import redact_pii
    from apps.api.app.ml.forgery import analyze_document_integrity
    from apps.api.app.ml.fraud import score_transfer
    from apps.api.app.ml.ocr import extract_fields_from_text
    from apps.api.app.ml.scam import check_scam_message
    from PIL import Image, ImageDraw

    leaves = [make_leaf(f"0x{i:064x}") for i in range(1, 8)]
    tree = build_merkle_tree(leaves)
    assert all(verify_merkle_proof(leaf, tree.proofs[leaf], tree.root) for leaf in leaves)
    assert not verify_merkle_proof(make_leaf("0x" + "a" * 64), tree.proofs[leaves[0]], tree.root)
    print(f"[OK] Merkle tree roundtrip passed ({len(leaves)} leaves, algo={tree.algorithm})")

    masked = redact_pii("Aadhaar 1234 5678 9012 PAN ABCDE1234F +919876543210 user@domain.in")
    assert all(x not in masked for x in ("1234 5678 9012", "ABCDE1234F", "9876543210", "user@domain.in"))
    print("[OK] PII redaction passed (Aadhaar, PAN, phone, email masked)")

    ocr_out = extract_fields_from_text("Rent Agreement Name: Ravi Sharma Rs. 15,000 District: Pune 411001 Date: 01/05/2026")
    assert ocr_out["detected_document_type"] == "rent_agreement" and ocr_out["pincode"] == "411001"
    print(f"[OK] OCR field extraction passed (fields={list(ocr_out.keys())})")

    # Forgery ELA clean vs tampered
    img = Image.new("RGB", (220, 160), (248, 245, 238))
    draw = ImageDraw.Draw(img)
    draw.rectangle([20, 20, 180, 32], fill=(50, 50, 50))
    b1 = io.BytesIO()
    img.save(b1, format="JPEG", quality=90)
    b1.seek(0)
    clean_res = analyze_document_integrity(b1.getvalue(), "clean.jpg")
    tamp = Image.open(b1).convert("RGB")
    td = ImageDraw.Draw(tamp)
    td.rectangle([100, 80, 200, 140], fill=(255, 255, 255))
    td.text((108, 100), "Rs 99999", fill=(200, 0, 0))
    b2 = io.BytesIO()
    tamp.save(b2, format="JPEG", quality=98)
    tamp_res = analyze_document_integrity(b2.getvalue(), "tampered.jpg")
    assert tamp_res["score"] >= clean_res["score"]
    print(f"[OK] ELA Forgery check passed (clean={clean_res['score']}, tampered={tamp_res['score']})")

    norm = score_transfer(amount_inr=12000, hour_of_day=14, is_new_recipient=False, tx_count_24h=1)
    risk = score_transfer(amount_inr=190000, hour_of_day=2, is_new_recipient=True, tx_count_24h=7)
    assert risk["score"] > norm["score"] and risk["flagged"]
    print(f"[OK] Fraud check passed (normal={norm['score']}, risky={risk['score']}, engine={risk['engine']})")

    sc = check_scam_message("URGENT KYC expired! Share OTP or click http://bit.ly/x")
    assert sc["verdict"] == "high_risk"
    print(f"[OK] Scam checker passed (verdict={sc['verdict']}, score={sc['risk_score']})")

    # 4. Contract files sanity
    sols = sorted(pathlib.Path("contracts/src").glob("*.sol"))
    for s in sols:
        txt = s.read_text(encoding="utf-8")
        assert "pragma solidity ^0.8.24;" in txt
        assert txt.count("{") == txt.count("}")
    print(f"[OK] Solidity files sanity checked: {len(sols)} contracts")

    # 5. Thorough secret & private-key scan
    secret_pats = [
        ("private_key_hex", re.compile(r"0x[0-9a-fA-F]{64}")),
        ("openai_sk", re.compile(r"sk-[A-Za-z0-9]{20,}")),
        ("aws_key", re.compile(r"AKIA[0-9A-Z]{16}")),
        ("gh_token", re.compile(r"gh[pousr]_[A-Za-z0-9]{20,}")),
        ("pem_key", re.compile(r"BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY")),
    ]
    hits = []
    for p in pathlib.Path(".").rglob("*"):
        if p.is_file() and not any(x in p.parts for x in (".git", ".venv", "__pycache__", "node_modules")):
            if p.suffix in (".py", ".ts", ".tsx", ".js", ".sol", ".md", ".yml", ".yaml", ".json", ".example"):
                txt = p.read_text(encoding="utf-8", errors="ignore")
                for name, sp in secret_pats:
                    if sp.search(txt):
                        hits.append(f"{name}:{p}")
    assert not hits, f"Secret scan findings: {hits}"
    print("[OK] Secret & private-key scan clean: 0 findings")

    # 6. Check no tracked/non-gitignored large files (>500KB) outside .git
    big = [
        f"{p} ({p.stat().st_size // 1024}KB)"
        for p in pathlib.Path(".").rglob("*")
        if p.is_file()
        and not any(x in p.parts for x in (".git", ".venv", "node_modules"))
        and p.suffix != ".pkl"
        and p.stat().st_size > 512_000
    ]
    assert not big, f"Large files found: {big}"
    print("[OK] Large file check passed: 0 files > 500KB")


if __name__ == "__main__":
    main()
