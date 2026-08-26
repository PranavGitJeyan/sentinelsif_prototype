import pytest
import os
import json
import io
import asyncio
from httpx import AsyncClient, ASGITransport
from sqlalchemy import select
from backend.main import app
from backend.database import init_db, AsyncSessionLocal
from backend.models import User, Report, ExtractedResult
from backend.auth import hash_password, verify_password, create_access_token
from backend.safety.rules import (
    IOGPRule,
    ALLOWED_IOGP_RULES,
    InternalClassification,
    BinaryBucket,
    map_to_binary_bucket
)
from backend.safety.guardrails import apply_safety_guardrails
from backend.safety.gemini_pipeline import extract_sif_analysis, SafetyReportExtraction
from backend.pdf_processor import validate_and_extract_pdf_text
from backend.ml.baseline import train_sif_classifier

import uuid

async def get_test_token(role: str = "hse_officer") -> str:
    await init_db()
    async with AsyncSessionLocal() as session:
        email = "officer@oilindia.in" if role == "hse_officer" else "admin@oilindia.in"
        res = await session.execute(select(User).where(User.email == email))
        user = res.scalar_one_or_none()
        if not user:
            user = User(
                id=str(uuid.uuid4()),
                email=email,
                hashed_password=hash_password("SentinelPass2026!"),
                role=role,
                full_name=f"Test {role.title()}"
            )
            session.add(user)
            await session.commit()
        return create_access_token(user.id, user.role, user.email)

@pytest.mark.asyncio
async def test_01_empty_report_returns_422():
    """AC 1: Empty report returns HTTP 422."""
    token = await get_test_token("hse_officer")
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        res = await ac.post(
            "/api/reports",
            json={"raw_text": ""},
            headers={"Authorization": f"Bearer {token}"}
        )
        assert res.status_code == 422


@pytest.mark.asyncio
async def test_02_overlong_report_returns_422():
    """AC 2: Overlong report (>15000 chars) returns HTTP 422."""
    token = await get_test_token("hse_officer")
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        overlong_text = "Incident narrative report. " * 700  # >15000 chars
        res = await ac.post(
            "/api/reports",
            json={"raw_text": overlong_text},
            headers={"Authorization": f"Bearer {token}"}
        )
        assert res.status_code == 422


@pytest.mark.asyncio
async def test_03_invalid_enum_values_return_422():
    """AC 3: Invalid enum values in human feedback return HTTP 422."""
    token = await get_test_token("hse_officer")
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        res = await ac.post(
            "/api/reports/non-existent-id/feedback",
            json={
                "action": "INVALID_ACTION", # Must be Confirm, Override, Edit
                "corrected_classification": "UNKNOWN_CLASS",
                "reason": "Test reason"
            },
            headers={"Authorization": f"Bearer {token}"}
        )
        assert res.status_code == 422


@pytest.mark.asyncio
async def test_04_unauthenticated_mutation_returns_401():
    """AC 4: Unauthenticated mutation returns HTTP 401."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        res = await ac.post(
            "/api/reports",
            json={"raw_text": "During night maintenance at wellhead #42 pressure line broke."}
        )
        assert res.status_code == 401


@pytest.mark.asyncio
async def test_05_non_admin_cannot_perform_admin_actions():
    """AC 5: Non-admin (hse_officer) cannot perform admin actions (e.g., model training)."""
    token = await get_test_token("hse_officer")
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        res = await ac.post(
            "/api/models/train",
            json={"model_target": "brazil_baseline", "selected_dataset_ids": ["brazil_proxy_v1"]},
            headers={"Authorization": f"Bearer {token}"}
        )
        assert res.status_code == 403


@pytest.mark.asyncio
async def test_06_public_signup_cannot_create_admin():
    """AC 6: Public signup cannot create admin account; strictly creates hse_officer."""
    unique_email = f"officer_{uuid.uuid4().hex[:8]}@oilindia.in"
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        res = await ac.post(
            "/api/auth/signup",
            json={
                "email": unique_email,
                "password": "SecurePassword123!",
                "full_name": "New Officer"
            }
        )
        assert res.status_code == 201
        data = res.json()
        assert data["user"]["role"] == "hse_officer"


@pytest.mark.asyncio
async def test_07_invalid_credentials_return_generic_error():
    """AC 7: Invalid credentials return generic error without revealing account existence."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        res = await ac.post(
            "/api/auth/login",
            json={"email": "nonexistent@oilindia.in", "password": "WrongPassword!"}
        )
        assert res.status_code == 401
        assert "Invalid email or password" in res.json()["detail"]


def test_08_passwords_are_bcrypt_hashed_and_never_plaintext():
    """AC 8: Passwords are bcrypt hashed."""
    plain = "MySecretOilPassword2026!"
    hashed = hash_password(plain)
    assert hashed != plain
    assert hashed.startswith("$2b$")
    assert verify_password(plain, hashed) is True
    assert verify_password("WrongPassword", hashed) is False


def test_09_10_gemini_extraction_schema_validation():
    """AC 9 & 10: Pydantic v2 schema validates strictly and rejects invalid rules."""
    valid_payload = {
        "internal_classification": "SIF",
        "confidence": 0.92,
        "primary_iogp_rule": "Energy Isolation",
        "secondary_iogp_rules": ["Line of Fire"],
        "energy_source": "pressure",
        "control_failure": "absent",
        "hazard_source": "Flange manifold under 450 PSI",
        "failed_barrier": "LOTO zero-energy verification",
        "worker_exposure": "Roustabout in direct line of fire",
        "potential_consequence": "Hydrocarbon high pressure spray fatality",
        "activity": "Flange Separation",
        "location": "Digboi Well #42",
        "evidence_quote": "without executing LOTO or verifying bleed-off",
        "reasoning_summary": "High pressure energy release with missing isolation.",
        "review_required": False
    }
    obj = SafetyReportExtraction.model_validate(valid_payload)
    assert obj.internal_classification == "SIF"
    assert obj.primary_iogp_rule == "Energy Isolation"

    # Invalid classification
    with pytest.raises(Exception):
        invalid_payload = {**valid_payload, "internal_classification": "SAFE_EVENT"}
        SafetyReportExtraction.model_validate(invalid_payload)


def test_11_review_appears_in_sif_potential_kpis():
    """AC 11: Mandatory Safety Contract: Review always rolls up to SIF-potential."""
    assert map_to_binary_bucket("Review") == BinaryBucket.SIF_POTENTIAL
    assert map_to_binary_bucket("SIF") == BinaryBucket.SIF_POTENTIAL
    assert map_to_binary_bucket("Non-SIF") == BinaryBucket.NON_SIF_POTENTIAL


def test_12_energy_isolation_unclear_loto_never_becomes_nonsif():
    """AC 12: If Energy Isolation signals exist and LOTO is unclear, classification cannot be Non-SIF."""
    raw = "Operator broke the flange on 450 PSI line before depressurizing."
    llm_out = {
        "internal_classification": "Non-SIF",
        "confidence": 0.9,
        "primary_iogp_rule": "Energy Isolation",
        "evidence_quote": "broke the flange on 450 PSI line",
        "review_required": False
    }
    result = apply_safety_guardrails(raw, llm_out)
    assert result.internal_classification != InternalClassification.NON_SIF
    assert result.binary_bucket == BinaryBucket.SIF_POTENTIAL


def test_13_confined_space_unclear_controls_never_becomes_nonsif():
    """AC 13: Confined space with unclear atmospheric testing or attendant cannot be Non-SIF."""
    raw = "Contractor entered the mud pump pit without permit or gas test."
    llm_out = {
        "internal_classification": "Non-SIF",
        "confidence": 0.85,
        "primary_iogp_rule": "Confined Space",
        "evidence_quote": "entered the mud pump pit without permit",
        "review_required": False
    }
    result = apply_safety_guardrails(raw, llm_out)
    assert result.internal_classification != InternalClassification.NON_SIF
    assert result.binary_bucket == BinaryBucket.SIF_POTENTIAL


def test_14_evidence_quote_must_be_exact_substring():
    """AC 14: Evidence quote must be an exact substring of raw text."""
    raw = "Welder struck arc near diesel tank."
    # Case A: Exact substring
    llm_valid = {
        "internal_classification": "SIF",
        "confidence": 0.9,
        "primary_iogp_rule": "Hot Work",
        "evidence_quote": "struck arc near diesel tank",
        "review_required": False
    }
    res_valid = apply_safety_guardrails(raw, llm_valid)
    assert res_valid.extraction_failed is False

    # Case B: Hallucinated quote
    llm_invalid = {
        "internal_classification": "SIF",
        "confidence": 0.9,
        "primary_iogp_rule": "Hot Work",
        "evidence_quote": "Massive catastrophic refinery explosion",
        "review_required": False
    }
    res_invalid = apply_safety_guardrails(raw, llm_invalid)
    assert res_invalid.extraction_failed is True
    assert res_invalid.internal_classification == InternalClassification.REVIEW


def test_15_invalid_life_saving_rule_is_rejected():
    """AC 15: Rule outside 6 permitted IOGP values is rejected."""
    raw = "Worker drove vehicle without seatbelt on lease road."
    llm_out = {
        "internal_classification": "Review",
        "confidence": 0.8,
        "primary_iogp_rule": "Safe Driving & Seatbelts", # Not in 6 IOGP challenge rules
        "evidence_quote": "drove vehicle without seatbelt",
        "review_required": False
    }
    res = apply_safety_guardrails(raw, llm_out)
    assert res.primary_iogp_rule is None
    assert res.review_required is True


def test_16_conflicting_precedents_surfaced():
    """AC 16: Conflicting precedents are detected and force Review."""
    raw = "Worker unbolted high pressure manifold bypass line."
    llm_out = {
        "internal_classification": "SIF",
        "confidence": 0.85,
        "primary_iogp_rule": "Energy Isolation",
        "evidence_quote": "unbolted high pressure manifold",
        "review_required": False
    }
    precedents = [
        {"corrected_classification": "SIF", "similarity": 0.90},
        {"corrected_classification": "Non-SIF", "similarity": 0.87}
    ]
    res = apply_safety_guardrails(raw, llm_out, precedent_results=precedents)
    assert res.conflict_detected is True
    assert res.internal_classification == InternalClassification.REVIEW


def test_17_synthetic_records_labelled():
    """AC 17: Synthetic scenarios are clearly labelled as synthetic."""
    synthetic_csv = "data/synthetic/oil_gas_scenarios.csv"
    assert os.path.exists(synthetic_csv)
    with open(synthetic_csv, "r", encoding="utf-8") as f:
        content = f.read()
        assert "synthetic" in content
        assert "Oil India Limited context" in content


def test_18_brazilian_and_indian_datasets_do_not_mix_unless_explicitly_selected():
    """AC 18: Brazil proxy and Indian synthetic datasets have distinct directories and metadata."""
    assert os.path.exists("data/brazil/incidents.csv")
    assert os.path.exists("data/brazil/metadata.json")
    with open("data/brazil/metadata.json", "r") as f:
        meta_b = json.load(f)
        assert meta_b["country"] == "Brazil"
        assert meta_b["source_type"] == "real_public_proxy"

    assert os.path.exists("data/synthetic/metadata.json")
    with open("data/synthetic/metadata.json", "r") as f:
        meta_s = json.load(f)
        assert meta_s["country"] == "India"
        assert meta_s["source_type"] == "synthetic"


def test_19_missing_gemini_api_falls_back_safely():
    """AC 19: Missing Gemini API key falls back to conservative deterministic extraction."""
    raw = "During flange opening at wellhead without LOTO, 450 PSI line blew out gasket."
    result = extract_sif_analysis(raw_report_text=raw, api_key="")
    assert result["internal_classification"] in ["SIF", "Review"]
    assert result["binary_bucket"] == "SIF-potential"
    assert "Energy Isolation" in [result.get("primary_iogp_rule")] + result.get("secondary_iogp_rules", [])


def test_20_pdf_validation():
    """AC 20: PDF size/type validation rejects invalid headers or empty bytes."""
    # Test invalid header
    with pytest.raises(Exception) as exc:
        validate_and_extract_pdf_text(b"NOT_A_PDF_FILE_HEADER", filename="fake.pdf")
    assert "422" in str(exc.value) or "Invalid file format" in str(exc.value)


@pytest.mark.asyncio
async def test_21_health_endpoint():
    """AC 21: GET /health returns 200 without exposing secrets."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        res = await ac.get("/health")
        assert res.status_code == 200
        data = res.json()
        assert data["status"] == "healthy"
        assert data["service"] == "SentinelSIF"
        assert "password" not in json.dumps(data).lower()
        assert "secret" not in json.dumps(data).lower()


def test_24_model_metadata_records_exact_training_datasets():
    """AC 24: Model training manifest stores exact dataset IDs and metrics."""
    manifest_path = "models/brazil_baseline_v1/training_manifest.json"
    assert os.path.exists(manifest_path)
    with open(manifest_path, "r") as f:
        manifest = json.load(f)
        assert manifest["dataset_ids"] == ["brazil_proxy_v1"]
        assert "macro_f1" in manifest["metrics"]
        assert "sif_recall" in manifest["metrics"]
