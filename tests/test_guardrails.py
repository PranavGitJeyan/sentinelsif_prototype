import pytest
from backend.safety.rules import (
    IOGPRule,
    InternalClassification,
    BinaryBucket,
    map_to_binary_bucket
)
from backend.safety.guardrails import apply_safety_guardrails

def test_energy_isolation_unclear_loto_cannot_be_nonsif():
    """Guardrail 1: Energy Isolation signals with missing/unclear LOTO cannot be Non-SIF."""
    raw_text = "Roustabout attempted flange opening on 450 PSI separator line without LOTO or bleed-off verification."
    llm_output = {
        "internal_classification": "Non-SIF",
        "confidence": 0.8,
        "primary_iogp_rule": "Energy Isolation",
        "secondary_iogp_rules": [],
        "evidence_quote": "without LOTO or bleed-off verification",
        "review_required": False
    }

    result = apply_safety_guardrails(raw_text, llm_output)

    assert result.internal_classification != InternalClassification.NON_SIF
    assert result.binary_bucket == BinaryBucket.SIF_POTENTIAL
    assert result.review_required is True
    assert any("Energy Isolation signal with missing/unclear LOTO" in note for note in result.guardrail_notes)


def test_confined_space_missing_gas_test_cannot_be_nonsif():
    """Guardrail 2: Confined space entry without gas testing or permit cannot be Non-SIF."""
    raw_text = "Mechanic entered the mud pump pit confined space without gas test or attendant standby."
    llm_output = {
        "internal_classification": "Non-SIF",
        "confidence": 0.85,
        "primary_iogp_rule": "Confined Space",
        "secondary_iogp_rules": [],
        "evidence_quote": "without gas test or attendant standby",
        "review_required": False
    }

    result = apply_safety_guardrails(raw_text, llm_output)

    assert result.internal_classification != InternalClassification.NON_SIF
    assert result.binary_bucket == BinaryBucket.SIF_POTENTIAL
    assert result.review_required is True


def test_high_pressure_release_evaluates_energy_isolation_and_line_of_fire():
    """Guardrail 3: High pressure flange / manifold release adds Energy Isolation & Line of Fire."""
    raw_text = "While testing pressure line at 3800 PSI, the makeshift clamp sheared off causing whip check cable to snap."
    llm_output = {
        "internal_classification": "SIF",
        "confidence": 0.9,
        "primary_iogp_rule": None,
        "secondary_iogp_rules": [],
        "evidence_quote": "makeshift clamp sheared off",
        "review_required": False
    }

    result = apply_safety_guardrails(raw_text, llm_output)

    assert result.primary_iogp_rule == IOGPRule.ENERGY_ISOLATION.value
    assert IOGPRule.LINE_OF_FIRE.value in result.secondary_iogp_rules or result.primary_iogp_rule == IOGPRule.LINE_OF_FIRE.value


def test_suspended_load_evaluates_safe_lifting():
    """Guardrail 4: Suspended crane load over personnel evaluates Safe Mechanical Lifting and Line of Fire."""
    raw_text = "A 25-ton casing collar was hoisted by crane while roughneck stood beneath the load."
    llm_output = {
        "internal_classification": "Non-SIF",
        "confidence": 0.7,
        "primary_iogp_rule": None,
        "secondary_iogp_rules": [],
        "evidence_quote": "stood beneath the load",
        "review_required": False
    }

    result = apply_safety_guardrails(raw_text, llm_output)

    assert result.binary_bucket == BinaryBucket.SIF_POTENTIAL
    assert result.primary_iogp_rule == IOGPRule.SAFE_MECHANICAL_LIFTING.value
    assert IOGPRule.LINE_OF_FIRE.value in result.secondary_iogp_rules


def test_hallucinated_evidence_quote_triggers_review_and_extraction_failed():
    """Guardrail 5: If evidence quote is not an exact substring, trigger Review and extraction_failed=True."""
    raw_text = "Worker slipped in the canteen near water puddle."
    llm_output = {
        "internal_classification": "Non-SIF",
        "confidence": 0.9,
        "primary_iogp_rule": None,
        "secondary_iogp_rules": [],
        "evidence_quote": "Worker fractured his skull in catastrophic explosion", # Hallucinated quote
        "review_required": False
    }

    result = apply_safety_guardrails(raw_text, llm_output)

    assert result.internal_classification == InternalClassification.REVIEW
    assert result.binary_bucket == BinaryBucket.SIF_POTENTIAL
    assert result.extraction_failed is True
    assert result.review_required is True
    assert any("Hallucinated / non-verbatim evidence quote" in note for note in result.guardrail_notes)


def test_invalid_iogp_rule_rejected():
    """Guardrail 6: Invalid Life-Saving Rule outside the 6 challenge rules is rejected and flagged for review."""
    raw_text = "Worker failed to wear safety glasses while typing on laptop."
    llm_output = {
        "internal_classification": "Non-SIF",
        "confidence": 0.8,
        "primary_iogp_rule": "PPE Compliance & Eye Safety", # Not one of 6 IOGP rules
        "secondary_iogp_rules": [],
        "evidence_quote": "failed to wear safety glasses",
        "review_required": False
    }

    result = apply_safety_guardrails(raw_text, llm_output)

    assert result.primary_iogp_rule is None
    assert result.review_required is True
    assert any("rejected: not in 6 challenge-specified IOGP rules" in note for note in result.guardrail_notes)


def test_out_of_bounds_confidence_reset_to_review():
    """Guardrail 7: Confidence outside [0.0, 1.0] resets to Review."""
    raw_text = "Routine daily maintenance log sheet recorded."
    llm_output = {
        "internal_classification": "Non-SIF",
        "confidence": 99.5, # Out of bounds (0-1 expected)
        "primary_iogp_rule": None,
        "secondary_iogp_rules": [],
        "evidence_quote": "Routine daily maintenance",
        "review_required": False
    }

    result = apply_safety_guardrails(raw_text, llm_output)

    assert result.internal_classification == InternalClassification.REVIEW
    assert result.review_required is True
    assert result.confidence == 0.5


def test_conflicting_precedents_surface_conflict():
    """Guardrail 8: Conflicting precedents force Review and flag conflict."""
    raw_text = "Roustabout stepped across high pressure mud discharge manifold."
    llm_output = {
        "internal_classification": "Non-SIF",
        "confidence": 0.8,
        "primary_iogp_rule": "Energy Isolation",
        "secondary_iogp_rules": [],
        "evidence_quote": "stepped across high pressure mud",
        "review_required": False
    }
    precedents = [
        {"corrected_classification": "SIF", "similarity": 0.88},
        {"corrected_classification": "Non-SIF", "similarity": 0.85}
    ]

    result = apply_safety_guardrails(raw_text, llm_output, precedent_results=precedents)

    assert result.conflict_detected is True
    assert result.internal_classification == InternalClassification.REVIEW
    assert result.binary_bucket == BinaryBucket.SIF_POTENTIAL
    assert result.review_required is True


def test_conservative_rollup_review_always_sif_potential():
    """Mandatory Rule: Review must always roll up to SIF-potential in binary bucket."""
    assert map_to_binary_bucket(InternalClassification.REVIEW) == BinaryBucket.SIF_POTENTIAL
    assert map_to_binary_bucket("Review") == BinaryBucket.SIF_POTENTIAL
    assert map_to_binary_bucket(InternalClassification.SIF) == BinaryBucket.SIF_POTENTIAL
    assert map_to_binary_bucket(InternalClassification.NON_SIF) == BinaryBucket.NON_SIF_POTENTIAL
