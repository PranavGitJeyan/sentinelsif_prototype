import uuid
from datetime import datetime, timezone
from sqlalchemy import (
    Column,
    String,
    Text,
    Float,
    Boolean,
    Integer,
    DateTime,
    ForeignKey
)
from sqlalchemy.orm import relationship
try:
    from database import Base
except ImportError:
    from backend.database import Base

def generate_uuid() -> str:
    return str(uuid.uuid4())

def utc_now() -> datetime:
    return datetime.now(timezone.utc)

class User(Base):
    __tablename__ = "users"
    __table_args__ = {"extend_existing": True}

    id = Column(String(36), primary_key=True, default=generate_uuid)
    email = Column(String(255), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    role = Column(String(50), default="hse_officer", nullable=False)  # "hse_officer" | "admin"
    full_name = Column(String(255), nullable=False)
    created_at = Column(DateTime, default=utc_now, nullable=False)

    feedback_entries = relationship("FeedbackLog", back_populates="reviewer")


class Report(Base):
    __tablename__ = "reports"
    __table_args__ = {"extend_existing": True}

    id = Column(String(36), primary_key=True, default=generate_uuid)
    raw_text = Column(Text, nullable=False)
    source_type = Column(String(50), default="manual_paste", nullable=False)  # real_public_proxy, synthetic, manual_paste, pdf_upload, authorised_enterprise
    country = Column(String(100), default="India", nullable=False)
    company_context = Column(String(255), default="Oil India Limited context", nullable=False)
    sector = Column(String(100), default="Oil and Gas", nullable=False)
    created_at = Column(DateTime, default=utc_now, nullable=False)
    status = Column(String(50), default="processed", nullable=False)

    extracted_result = relationship("ExtractedResult", back_populates="report", uselist=False, cascade="all, delete-orphan")
    feedback_entries = relationship("FeedbackLog", back_populates="report", cascade="all, delete-orphan")
    embedding = relationship("EmbeddingRecord", back_populates="report", uselist=False, cascade="all, delete-orphan")


class ExtractedResult(Base):
    __tablename__ = "extracted_results"
    __table_args__ = {"extend_existing": True}

    id = Column(String(36), primary_key=True, default=generate_uuid)
    report_id = Column(String(36), ForeignKey("reports.id"), nullable=False, unique=True, index=True)
    internal_classification = Column(String(50), nullable=False)  # SIF, Non-SIF, Review
    binary_bucket = Column(String(50), nullable=False)  # SIF-potential, Non-SIF-potential
    primary_iogp_rule = Column(String(100), nullable=True)
    secondary_iogp_rules = Column(Text, default="[]", nullable=False)  # JSON-encoded array
    energy_source = Column(String(50), default="unknown", nullable=False)
    control_failure = Column(String(50), default="unclear", nullable=False)
    hazard_source = Column(String(255), nullable=False)
    failed_barrier = Column(String(255), nullable=False)
    worker_exposure = Column(String(255), nullable=False)
    potential_consequence = Column(String(255), nullable=False)
    activity = Column(String(255), default="General Operations", nullable=False)
    location = Column(String(255), default="Unspecified Site", nullable=False)
    evidence_quote = Column(Text, nullable=False)
    reasoning_summary = Column(Text, nullable=False)
    confidence = Column(Float, default=0.5, nullable=False)
    review_required = Column(Boolean, default=False, nullable=False)
    extraction_failed = Column(Boolean, default=False, nullable=False)
    final_decision_source = Column(String(50), default="llm", nullable=False)
    guardrail_notes = Column(Text, default="[]", nullable=False)  # JSON-encoded array
    model_version = Column(String(100), default="sentinel-sif-v1", nullable=False)
    created_at = Column(DateTime, default=utc_now, nullable=False)

    report = relationship("Report", back_populates="extracted_result")


class FeedbackLog(Base):
    __tablename__ = "feedback_log"
    __table_args__ = {"extend_existing": True}

    id = Column(String(36), primary_key=True, default=generate_uuid)
    report_id = Column(String(36), ForeignKey("reports.id"), nullable=False, index=True)
    reviewer_id = Column(String(36), ForeignKey("users.id"), nullable=False)
    action = Column(String(50), nullable=False)  # Confirm, Override, Edit
    original_classification = Column(String(50), nullable=False)
    corrected_classification = Column(String(50), nullable=False)
    corrected_rules = Column(Text, default="[]", nullable=False)  # JSON-encoded array
    reason = Column(Text, nullable=False)
    approval_status = Column(String(50), default="approved", nullable=False)  # pending, approved, rejected
    model_version = Column(String(100), default="sentinel-sif-v1", nullable=False)
    dataset_version = Column(String(100), default="synthetic_oil_gas_v1", nullable=False)
    created_at = Column(DateTime, default=utc_now, nullable=False)

    report = relationship("Report", back_populates="feedback_entries")
    reviewer = relationship("User", back_populates="feedback_entries")


class EmbeddingRecord(Base):
    __tablename__ = "embeddings"
    __table_args__ = {"extend_existing": True}

    id = Column(String(36), primary_key=True, default=generate_uuid)
    report_id = Column(String(36), ForeignKey("reports.id"), nullable=False, unique=True, index=True)
    embedding_json = Column(Text, nullable=False)  # JSON-serialized float vector
    embedding_model = Column(String(100), default="all-MiniLM-L6-v2", nullable=False)
    embedding_dimension = Column(Integer, default=384, nullable=False)
    source_type = Column(String(50), nullable=False)
    feedback_status = Column(String(50), default="unreviewed", nullable=False)  # unreviewed, approved
    reviewer_id = Column(String(36), nullable=True)
    corrected_classification = Column(String(50), nullable=True)
    created_at = Column(DateTime, default=utc_now, nullable=False)

    report = relationship("Report", back_populates="embedding")


class DatasetRecord(Base):
    __tablename__ = "datasets"
    __table_args__ = {"extend_existing": True}

    id = Column(String(36), primary_key=True, default=generate_uuid)
    dataset_id = Column(String(100), unique=True, index=True, nullable=False)
    dataset_name = Column(String(255), nullable=False)
    company = Column(String(255), nullable=False)
    country = Column(String(100), nullable=False)
    sector = Column(String(100), nullable=False)
    source_type = Column(String(50), nullable=False)
    row_count = Column(Integer, default=0, nullable=False)
    status = Column(String(50), default="ready", nullable=False)
    metadata_json = Column(Text, nullable=False)
    created_at = Column(DateTime, default=utc_now, nullable=False)


class ModelVersion(Base):
    __tablename__ = "model_versions"
    __table_args__ = {"extend_existing": True}

    id = Column(String(36), primary_key=True, default=generate_uuid)
    model_name = Column(String(255), nullable=False)
    version = Column(String(50), nullable=False)
    base_dataset_ids = Column(Text, nullable=False)  # JSON array
    model_type = Column(String(100), nullable=False)  # TF-IDF + LogisticRegression / LinearSVC
    hyperparameters_json = Column(Text, nullable=False)
    metrics_json = Column(Text, nullable=False)
    artifact_path = Column(String(500), nullable=False)
    is_active = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime, default=utc_now, nullable=False)


class AuditEvent(Base):
    __tablename__ = "audit_events"
    __table_args__ = {"extend_existing": True}

    id = Column(String(36), primary_key=True, default=generate_uuid)
    user_id = Column(String(36), nullable=True)
    action = Column(String(100), nullable=False)
    resource_type = Column(String(100), nullable=False)
    resource_id = Column(String(100), nullable=True)
    details_json = Column(Text, default="{}", nullable=False)
    created_at = Column(DateTime, default=utc_now, nullable=False)
