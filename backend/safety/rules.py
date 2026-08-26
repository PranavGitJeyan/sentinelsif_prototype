from enum import Enum
from typing import List, Optional

class IOGPRule(str, Enum):
    ENERGY_ISOLATION = "Energy Isolation"
    WORK_AT_HEIGHT = "Work at Height"
    LINE_OF_FIRE = "Line of Fire"
    CONFINED_SPACE = "Confined Space"
    HOT_WORK = "Hot Work"
    SAFE_MECHANICAL_LIFTING = "Safe Mechanical Lifting"

ALLOWED_IOGP_RULES = {rule.value for rule in IOGPRule}

class EnergySource(str, Enum):
    PRESSURE = "pressure"
    ELECTRICAL = "electrical"
    MECHANICAL = "mechanical"
    GRAVITY = "gravity"
    THERMAL = "thermal"
    CHEMICAL = "chemical"
    BIOLOGICAL = "biological"
    VEHICLE = "vehicle"
    UNKNOWN = "unknown"
    OTHER = "other"

class ControlFailure(str, Enum):
    ABSENT = "absent"
    INEFFECTIVE = "ineffective"
    BYPASSED = "bypassed"
    NOT_FOLLOWED = "not_followed"
    UNCLEAR = "unclear"
    UNKNOWN = "unknown"

class InternalClassification(str, Enum):
    SIF = "SIF"
    NON_SIF = "Non-SIF"
    REVIEW = "Review"

class BinaryBucket(str, Enum):
    SIF_POTENTIAL = "SIF-potential"
    NON_SIF_POTENTIAL = "Non-SIF-potential"

class HumanDecision(str, Enum):
    PENDING = "Pending"
    CONFIRMED = "Confirmed"
    OVERRIDDEN = "Overridden"

class DecisionSource(str, Enum):
    LLM = "llm"
    DETERMINISTIC_GUARDRAIL = "deterministic_guardrail"
    HUMAN_OVERRIDE = "human_override"
    CONFLICT_POLICY = "conflict_policy"
    FALLBACK = "fallback"

def map_to_binary_bucket(internal_classification: InternalClassification | str) -> BinaryBucket:
    """
    Mandatory Safety Contract:
    Review must always roll up into SIF-potential for all binary metrics, KPIs, and reporting.
    Review never silently appears as Non-SIF-potential.
    """
    if isinstance(internal_classification, str):
        val = internal_classification.strip()
    else:
        val = internal_classification.value
        
    if val in (InternalClassification.SIF.value, InternalClassification.REVIEW.value, "SIF", "Review"):
        return BinaryBucket.SIF_POTENTIAL
    return BinaryBucket.NON_SIF_POTENTIAL

def validate_iogp_rules(rules: List[str]) -> List[str]:
    """Validates that all assigned rules are strictly within the 6 challenge-specified IOGP rules."""
    valid = []
    for r in rules:
        if r in ALLOWED_IOGP_RULES:
            valid.append(r)
    return valid
