import re
from typing import Dict, Any, List, Optional, Tuple
from backend.safety.rules import (
    IOGPRule,
    ALLOWED_IOGP_RULES,
    InternalClassification,
    BinaryBucket,
    DecisionSource,
    map_to_binary_bucket
)

class GuardrailResult:
    def __init__(
        self,
        internal_classification: InternalClassification,
        binary_bucket: BinaryBucket,
        primary_iogp_rule: Optional[str],
        secondary_iogp_rules: List[str],
        confidence: float,
        review_required: bool,
        extraction_failed: bool,
        decision_source: DecisionSource,
        guardrail_notes: List[str],
        conflict_detected: bool = False,
        conflicting_precedents: Optional[List[Dict[str, Any]]] = None
    ):
        self.internal_classification = internal_classification
        self.binary_bucket = binary_bucket
        self.primary_iogp_rule = primary_iogp_rule
        self.secondary_iogp_rules = secondary_iogp_rules
        self.confidence = confidence
        self.review_required = review_required
        self.extraction_failed = extraction_failed
        self.decision_source = decision_source
        self.guardrail_notes = guardrail_notes
        self.conflict_detected = conflict_detected
        self.conflicting_precedents = conflicting_precedents or []

    def to_dict(self) -> Dict[str, Any]:
        return {
            "internal_classification": self.internal_classification.value,
            "binary_bucket": self.binary_bucket.value,
            "primary_iogp_rule": self.primary_iogp_rule,
            "secondary_iogp_rules": self.secondary_iogp_rules,
            "confidence": round(self.confidence, 3),
            "review_required": self.review_required,
            "extraction_failed": self.extraction_failed,
            "final_decision_source": self.decision_source.value,
            "guardrail_notes": self.guardrail_notes,
            "conflict_detected": self.conflict_detected,
            "conflicting_precedents": self.conflicting_precedents
        }


def apply_safety_guardrails(
    raw_report_text: str,
    llm_output: Dict[str, Any],
    precedent_results: Optional[List[Dict[str, Any]]] = None
) -> GuardrailResult:
    """
    Applies deterministic post-LLM guardrails.
    The final classification is always the MORE CONSERVATIVE result of LLM output and safety guardrails.
    """
    notes: List[str] = []
    extraction_failed = bool(llm_output.get("extraction_failed", False))
    
    # 1. Base values from LLM
    llm_classification_str = llm_output.get("internal_classification", "Review")
    if llm_classification_str not in [e.value for e in InternalClassification]:
        llm_classification = InternalClassification.REVIEW
        notes.append(f"Invalid internal_classification '{llm_classification_str}' received from LLM; defaulted to Review.")
    else:
        llm_classification = InternalClassification(llm_classification_str)

    confidence = float(llm_output.get("confidence", 0.5))
    primary_rule = llm_output.get("primary_iogp_rule")
    secondary_rules = llm_output.get("secondary_iogp_rules", []) or []
    if isinstance(secondary_rules, str):
        secondary_rules = [r.strip() for r in secondary_rules.split(",") if r.strip()]
    
    evidence_quote = llm_output.get("evidence_quote", "")
    review_required = bool(llm_output.get("review_required", False))
    decision_source = DecisionSource.LLM

    # 2. Rule 7: Validate confidence range [0.0, 1.0]
    if not (0.0 <= confidence <= 1.0):
        notes.append(f"Confidence {confidence} was out of valid bounds [0.0, 1.0]. Reset to Review.")
        confidence = 0.5
        llm_classification = InternalClassification.REVIEW
        review_required = True
        decision_source = DecisionSource.DETERMINISTIC_GUARDRAIL

    # 3. Rule 6: Validate IOGP Rules are strictly within the 6 allowed values
    if primary_rule and primary_rule not in ALLOWED_IOGP_RULES:
        notes.append(f"Primary rule '{primary_rule}' rejected: not in 6 challenge-specified IOGP rules.")
        primary_rule = None
        llm_classification = InternalClassification.REVIEW
        review_required = True
        decision_source = DecisionSource.DETERMINISTIC_GUARDRAIL
    
    sanitized_secondary = []
    for r in secondary_rules:
        if r in ALLOWED_IOGP_RULES:
            sanitized_secondary.append(r)
        else:
            notes.append(f"Secondary rule '{r}' rejected: not in 6 allowed IOGP rules.")
            review_required = True
    secondary_rules = sanitized_secondary

    # 4. Rule 5: Verbatim Evidence Quote Check
    # Evidence quote MUST be an exact verbatim substring of the raw report text
    if evidence_quote:
        if evidence_quote not in raw_report_text:
            notes.append("Hallucinated / non-verbatim evidence quote detected! Quote is not an exact substring of raw incident report.")
            llm_classification = InternalClassification.REVIEW
            review_required = True
            extraction_failed = True
            decision_source = DecisionSource.DETERMINISTIC_GUARDRAIL
    else:
        # No evidence quote provided on potential hazard
        if llm_classification != InternalClassification.NON_SIF:
            notes.append("No verbatim evidence quote supplied for non-trivial event; requiring human review.")
            review_required = True

    # 5. Rule 8: Check for conflicting precedents
    conflict_detected = False
    conflicting_precedents = []
    if precedent_results and len(precedent_results) >= 2:
        classes = {p.get("corrected_classification") or p.get("internal_classification") for p in precedent_results if p}
        # If there are both SIF and Non-SIF among top precedents above threshold
        if len(classes) > 1 and ("SIF" in classes or "SIF-potential" in classes) and ("Non-SIF" in classes or "Non-SIF-potential" in classes):
            conflict_detected = True
            conflicting_precedents = precedent_results
            llm_classification = InternalClassification.REVIEW
            review_required = True
            decision_source = DecisionSource.CONFLICT_POLICY
            notes.append("Conflicting approved human review precedents retrieved above similarity threshold. Flagged for review.")

    # 6. Domain-specific physical energy & barrier signals in raw text
    text_lower = raw_report_text.lower()

    # Signal A: Energy Isolation (LOTO, depressurization, bleed-off, high-pressure lines, flange opening, manifold)
    energy_iso_terms = ["loto", "lockout", "tagout", "bleed-off", "bleed off", "flange", "manifold", "zero energy", "depressuri", "kill line", "choke line", "bop", "blowout preventer", "pressure line", "high pressure", "pressure test", "psi"]
    has_energy_iso_signal = any(term in text_lower for term in energy_iso_terms)
    
    # Missing control signals
    isolation_unclear = any(w in text_lower for w in ["without loto", "without locking", "unverified", "without bleed", "before depressuri", "failed to isolate", "did not isolate", "not isolated", "residual pressure", "gasket blow", "blew out", "jugaad", "makeshift", "sheared off"])

    if has_energy_iso_signal:
        # Rule 3: Evaluate Energy Isolation & Line of Fire
        if not primary_rule:
            primary_rule = IOGPRule.ENERGY_ISOLATION.value
            notes.append("Deterministic guardrail mapped primary hazard to Energy Isolation.")
        elif IOGPRule.ENERGY_ISOLATION.value not in [primary_rule] + secondary_rules:
            secondary_rules.append(IOGPRule.ENERGY_ISOLATION.value)
            notes.append("Deterministic guardrail added Energy Isolation to secondary rules.")

        if any(w in text_lower for w in ["line of fire", "spray", "blew out", "snap", "whip check", "sheared", "struck", "spray"]) and IOGPRule.LINE_OF_FIRE.value not in [primary_rule] + secondary_rules:
            secondary_rules.append(IOGPRule.LINE_OF_FIRE.value)
            notes.append("Deterministic guardrail added Line of Fire hazard.")

        # Rule 1: If Energy Isolation signals exist and controls missing/unclear -> CANNOT be Non-SIF
        if isolation_unclear or llm_classification == InternalClassification.NON_SIF:
            if llm_classification == InternalClassification.NON_SIF:
                notes.append("Mandatory Safety Guardrail 1: Energy Isolation signal with missing/unclear LOTO or line breaking cannot be classified as Non-SIF. Escalated to SIF / Review.")
                llm_classification = InternalClassification.SIF if isolation_unclear else InternalClassification.REVIEW
                review_required = True
                decision_source = DecisionSource.DETERMINISTIC_GUARDRAIL

    # Signal B: Confined Space (entry permit, atmospheric testing, ventilation, attendant)
    confined_space_terms = ["confined space", "tank entry", "pit entry", "vessel entry", "manhole", "mud pit", "pump pit", "separator drum", "tank", "pit"]
    has_cs_signal = any(term in text_lower for term in confined_space_terms)
    cs_controls_unclear = any(w in text_lower for w in ["without ptw", "without permit", "no gas test", "without gas test", "no attendant", "without attendant", "unventilated", "h2s", "toxic gas", "asphyxiat"])

    if has_cs_signal:
        if not primary_rule:
            primary_rule = IOGPRule.CONFINED_SPACE.value
            notes.append("Deterministic guardrail mapped primary hazard to Confined Space.")
        elif IOGPRule.CONFINED_SPACE.value not in [primary_rule] + secondary_rules:
            secondary_rules.append(IOGPRule.CONFINED_SPACE.value)
            notes.append("Deterministic guardrail added Confined Space to secondary rules.")

        # Rule 2: If Confined Space signals exist and controls missing/unclear -> CANNOT be Non-SIF
        if cs_controls_unclear or llm_classification == InternalClassification.NON_SIF:
            if llm_classification == InternalClassification.NON_SIF:
                notes.append("Mandatory Safety Guardrail 2: Confined Space signal with unverified atmospheric testing or attendant cannot be Non-SIF. Escalated to SIF / Review.")
                llm_classification = InternalClassification.SIF if cs_controls_unclear else InternalClassification.REVIEW
                review_required = True
                decision_source = DecisionSource.DETERMINISTIC_GUARDRAIL

    # Signal C: Safe Mechanical Lifting & Line of Fire (suspended load, crane, scaffold collapse)
    lifting_terms = ["crane", "suspended load", "rig floor hoist", "winch", "derrick", "scaffold", "dropped object", "slings snapped", "rotary table"]
    has_lifting_signal = any(term in text_lower for term in lifting_terms)
    lifting_hazard = any(w in text_lower for w in ["beneath the load", "under the load", "unstable scaffold", "line of fire", "whip check", "struck by", "swung near", "dropped", "fell from"])

    if has_lifting_signal and lifting_hazard:
        # Rule 4: Evaluate Safe Mechanical Lifting and Line of Fire
        if not primary_rule:
            primary_rule = IOGPRule.SAFE_MECHANICAL_LIFTING.value
            notes.append("Deterministic guardrail mapped primary hazard to Safe Mechanical Lifting.")
        if IOGPRule.LINE_OF_FIRE.value not in [primary_rule] + secondary_rules:
            secondary_rules.append(IOGPRule.LINE_OF_FIRE.value)
            notes.append("Deterministic guardrail added Line of Fire to secondary rules.")

        if llm_classification == InternalClassification.NON_SIF:
            notes.append("Mandatory Safety Guardrail 4: Heavy suspended load / height / crane line-of-fire exposure cannot be classified as Non-SIF.")
            llm_classification = InternalClassification.SIF
            review_required = True
            decision_source = DecisionSource.DETERMINISTIC_GUARDRAIL

    # Signal D: Hot Work near Hydrocarbon Systems
    hot_work_terms = ["hot work", "welding", "torch cutting", "grinding"]
    has_hot_work_signal = any(term in text_lower for term in hot_work_terms)
    hc_present = any(w in text_lower for w in ["hydrocarbon", "crude oil", "gas line", "lel", "explosive", "separator", "ggs", "manifold"])
    if has_hot_work_signal and hc_present:
        if not primary_rule:
            primary_rule = IOGPRule.HOT_WORK.value
        elif IOGPRule.HOT_WORK.value not in [primary_rule] + secondary_rules:
            secondary_rules.append(IOGPRule.HOT_WORK.value)
        if llm_classification == InternalClassification.NON_SIF:
            notes.append("Hot work in hydrocarbon zone without confirmed verification escalated from Non-SIF to SIF / Review.")
            llm_classification = InternalClassification.SIF
            review_required = True
            decision_source = DecisionSource.DETERMINISTIC_GUARDRAIL

    # 7. Final Binary Rollup Rule:
    # Review ALWAYS maps to SIF-potential
    binary_bucket = map_to_binary_bucket(llm_classification)
    if llm_classification == InternalClassification.REVIEW:
        review_required = True

    return GuardrailResult(
        internal_classification=llm_classification,
        binary_bucket=binary_bucket,
        primary_iogp_rule=primary_rule,
        secondary_iogp_rules=list(set(secondary_rules)),
        confidence=confidence,
        review_required=review_required,
        extraction_failed=extraction_failed,
        decision_source=decision_source,
        guardrail_notes=notes,
        conflict_detected=conflict_detected,
        conflicting_precedents=conflicting_precedents
    )
