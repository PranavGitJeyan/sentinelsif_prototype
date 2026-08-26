from datetime import datetime
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, EmailStr, Field, field_validator, model_validator, ConfigDict
from backend.safety.rules import (
    InternalClassification,
    BinaryBucket,
    HumanDecision,
    DecisionSource,
    ALLOWED_IOGP_RULES
)

# ----------------- AUTH SCHEMAS -----------------
class UserSignup(BaseModel):
    email: str = Field(..., description="Enterprise email address")
    password: str = Field(..., min_length=8, max_length=128, description="Password with minimum 8 characters")
    full_name: Optional[str] = Field(None, description="Full name of user")
    fullName: Optional[str] = Field(None, description="CamelCase alias for full name")
    name: Optional[str] = Field(None, description="Short alias for full name")
    role: Optional[str] = Field(None, description="Ignored on public signup; always restricted to hse_officer")

    @field_validator("email")
    @classmethod
    def validate_clean_email(cls, v: str) -> str:
        cleaned = v.strip().lower()
        if "@" not in cleaned or "." not in cleaned.split("@")[-1]:
            raise ValueError("Please provide a valid email address (e.g. officer@oilindia.in)")
        return cleaned

    @model_validator(mode="after")
    def resolve_name(self) -> "UserSignup":
        chosen = self.full_name or self.fullName or self.name
        if not chosen or len(chosen.strip()) < 2:
            raise ValueError("Full name must be at least 2 characters long.")
        self.full_name = chosen.strip()
        return self

class UserLogin(BaseModel):
    email: str = Field(..., description="Enterprise email address")
    password: str = Field(..., min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def clean_login_email(cls, v: str) -> str:
        return v.strip().lower()

class UserResponse(BaseModel):
    id: str
    email: str
    role: str
    full_name: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


# ----------------- REPORT & EXTRACTION SCHEMAS -----------------
class ReportCreate(BaseModel):
    raw_text: Optional[str] = Field(None, description="Industrial incident narrative")
    text: Optional[str] = Field(None, description="Alias for raw_text")
    incident_text: Optional[str] = Field(None, description="Alias for raw_text")
    description: Optional[str] = Field(None, description="Alias for raw_text")
    narrative: Optional[str] = Field(None, description="Alias for raw_text")
    source_type: Optional[str] = Field("manual_paste", description="manual_paste, synthetic, pdf_upload, real_public_proxy")
    country: Optional[str] = Field("India", max_length=100)
    company_context: Optional[str] = Field("Oil India Limited context", max_length=255)
    sector: Optional[str] = Field("Oil and Gas", max_length=100)
    api_key: Optional[str] = Field(None, description="Optional custom Google Gemini API Key for BYOK")

    @model_validator(mode="after")
    def resolve_raw_text(self) -> "ReportCreate":
        resolved = self.raw_text or self.text or self.incident_text or self.description or self.narrative
        if not resolved or not resolved.strip():
            raise ValueError("Please provide the incident narrative text.")
        cleaned = resolved.strip()
        if len(cleaned) < 10:
            raise ValueError("Incident narrative is too short (minimum 10 characters required).")
        if len(cleaned) > 15000:
            raise ValueError("Incident narrative is too long (maximum 15,000 characters allowed).")
        self.raw_text = cleaned
        return self

class ExtractedResultResponse(BaseModel):
    id: str
    report_id: str
    internal_classification: str
    binary_bucket: str
    primary_iogp_rule: Optional[str] = None
    secondary_iogp_rules: List[str] = []
    energy_source: str
    control_failure: str
    hazard_source: str
    failed_barrier: str
    worker_exposure: str
    potential_consequence: str
    activity: str
    location: str
    evidence_quote: str
    reasoning_summary: str
    confidence: float
    review_required: bool
    extraction_failed: bool
    final_decision_source: str
    guardrail_notes: List[str] = []
    model_version: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

class FeedbackResponse(BaseModel):
    id: str
    report_id: str
    reviewer_id: str
    reviewer_name: Optional[str] = None
    action: str
    original_classification: str
    corrected_classification: str
    corrected_rules: List[str] = []
    reason: str
    approval_status: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

class ReportDetailResponse(BaseModel):
    id: str
    raw_text: str
    source_type: str
    country: str
    company_context: str
    sector: str
    status: str
    created_at: datetime
    extracted_result: Optional[ExtractedResultResponse] = None
    feedback_entries: List[FeedbackResponse] = []
    conflict_detected: bool = False
    conflicting_precedents: List[Dict[str, Any]] = []

    model_config = ConfigDict(from_attributes=True)

class ReportSummaryResponse(BaseModel):
    id: str
    short_text: str
    source_type: str
    country: str
    company_context: str
    internal_classification: str
    binary_bucket: str
    primary_iogp_rule: Optional[str] = None
    confidence: float
    review_required: bool
    human_decision: str
    created_at: datetime


# ----------------- FEEDBACK SUBMISSION -----------------
class FeedbackCreate(BaseModel):
    action: str = Field(..., description="Confirm, Override, Edit")
    corrected_classification: str = Field(..., description="SIF, Non-SIF, Review")
    corrected_rules: Optional[List[str]] = Field(default_factory=list)
    reason: str = Field(..., min_length=5, max_length=1000, description="HSE technical justification")

    @field_validator("action")
    @classmethod
    def validate_action(cls, v: str) -> str:
        if v not in ["Confirm", "Override", "Edit"]:
            raise ValueError("action must be Confirm, Override, or Edit")
        return v

    @field_validator("corrected_classification")
    @classmethod
    def validate_classification(cls, v: str) -> str:
        if v not in [e.value for e in InternalClassification]:
            raise ValueError(f"corrected_classification must be one of {[e.value for e in InternalClassification]}")
        return v


# ----------------- DASHBOARD & METRICS SCHEMAS -----------------
class DashboardKPIs(BaseModel):
    total_reports: int
    sif_potential_count: int  # Mandatory: includes Review
    non_sif_potential_count: int
    review_pending_count: int  # Subset of SIF-potential
    top_life_saving_rule: Optional[str] = None
    fallback_count: int
    synthetic_count: int
    real_proxy_count: int

class RuleDistributionItem(BaseModel):
    rule_name: str
    count: int
    percentage: float

class PrecursorDensityItem(BaseModel):
    category_name: str  # activity or location
    precursor_count: int  # SIF-potential count
    total_reports: int
    precursor_density: float  # precursor_count / total_reports
    sample_size_warning: bool  # True if total_reports < 5

class BarrierRankingItem(BaseModel):
    barrier_name: str
    failure_count: int
    primary_energy: str


# ----------------- DATASET & MODEL REGISTRY SCHEMAS -----------------
class DatasetInfo(BaseModel):
    dataset_id: str
    dataset_name: str
    company: str
    country: str
    sector: str
    source_type: str
    row_count: int
    status: str
    metadata: Dict[str, Any]

class ModelVersionInfo(BaseModel):
    id: str
    model_name: str
    version: str
    base_dataset_ids: List[str]
    model_type: str
    hyperparameters: Dict[str, Any]
    metrics: Dict[str, Any]
    is_active: bool
    created_at: datetime

class TrainModelRequest(BaseModel):
    model_target: str = Field(..., description="brazil_baseline, india_adapted, brazil_india_combined")
    selected_dataset_ids: List[str]
    model_type: Optional[str] = "TF-IDF + LogisticRegression"
    random_seed: Optional[int] = 42

class TrainModelResponse(BaseModel):
    status: str
    model_name: str
    version: str
    dataset_ids: List[str]
    metrics: Dict[str, Any]
    message: str
