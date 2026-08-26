-- ============================================================================
-- SentinelSIF Supabase / PostgreSQL Production Schema & pgvector Migration
-- Smart India Hackathon Problem Statement 165 - Oil India Limited
-- ============================================================================

-- 1. Enable Required PostgreSQL Extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "vector";

-- 2. Create Users Table
CREATE TABLE IF NOT EXISTS users (
    id VARCHAR(36) PRIMARY KEY DEFAULT uuid_generate_v4()::text,
    email VARCHAR(255) UNIQUE NOT NULL,
    hashed_password VARCHAR(255) NOT NULL,
    role VARCHAR(50) DEFAULT 'hse_officer' NOT NULL, -- 'hse_officer' | 'admin'
    full_name VARCHAR(255) NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now()) NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_users_email ON users(email);
CREATE INDEX IF NOT EXISTS idx_users_role ON users(role);

-- 3. Create Reports Table
CREATE TABLE IF NOT EXISTS reports (
    id VARCHAR(36) PRIMARY KEY DEFAULT uuid_generate_v4()::text,
    raw_text TEXT NOT NULL,
    source_type VARCHAR(50) DEFAULT 'manual_paste' NOT NULL, -- real_public_proxy, synthetic, manual_paste, pdf_upload, authorised_enterprise
    country VARCHAR(100) DEFAULT 'India' NOT NULL,
    company_context VARCHAR(255) DEFAULT 'Oil India Limited context' NOT NULL,
    sector VARCHAR(100) DEFAULT 'Oil and Gas' NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now()) NOT NULL,
    status VARCHAR(50) DEFAULT 'processed' NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_reports_source_type ON reports(source_type);
CREATE INDEX IF NOT EXISTS idx_reports_created_at ON reports(created_at DESC);

-- 4. Create Extracted Results Table
CREATE TABLE IF NOT EXISTS extracted_results (
    id VARCHAR(36) PRIMARY KEY DEFAULT uuid_generate_v4()::text,
    report_id VARCHAR(36) UNIQUE REFERENCES reports(id) ON DELETE CASCADE NOT NULL,
    internal_classification VARCHAR(50) NOT NULL, -- 'SIF' | 'Non-SIF' | 'Review'
    binary_bucket VARCHAR(50) NOT NULL, -- 'SIF-potential' | 'Non-SIF-potential'
    primary_iogp_rule VARCHAR(100),
    secondary_iogp_rules JSONB DEFAULT '[]'::jsonb NOT NULL,
    energy_source VARCHAR(50) DEFAULT 'unknown' NOT NULL,
    control_failure VARCHAR(50) DEFAULT 'unclear' NOT NULL,
    hazard_source VARCHAR(255) NOT NULL,
    failed_barrier VARCHAR(255) NOT NULL,
    worker_exposure VARCHAR(255) NOT NULL,
    potential_consequence VARCHAR(255) NOT NULL,
    activity VARCHAR(255) DEFAULT 'General Operations' NOT NULL,
    location VARCHAR(255) DEFAULT 'Unspecified Site' NOT NULL,
    evidence_quote TEXT NOT NULL,
    reasoning_summary TEXT NOT NULL,
    confidence FLOAT DEFAULT 0.5 NOT NULL,
    review_required BOOLEAN DEFAULT FALSE NOT NULL,
    extraction_failed BOOLEAN DEFAULT FALSE NOT NULL,
    final_decision_source VARCHAR(50) DEFAULT 'llm' NOT NULL,
    guardrail_notes JSONB DEFAULT '[]'::jsonb NOT NULL,
    model_version VARCHAR(100) DEFAULT 'sentinel-sif-v1' NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now()) NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_extracted_binary_bucket ON extracted_results(binary_bucket);
CREATE INDEX IF NOT EXISTS idx_extracted_review_required ON extracted_results(review_required);
CREATE INDEX IF NOT EXISTS idx_extracted_primary_iogp_rule ON extracted_results(primary_iogp_rule);

-- 5. Create Feedback Log Table (Immutable Human Review Audit)
CREATE TABLE IF NOT EXISTS feedback_log (
    id VARCHAR(36) PRIMARY KEY DEFAULT uuid_generate_v4()::text,
    report_id VARCHAR(36) REFERENCES reports(id) ON DELETE CASCADE NOT NULL,
    reviewer_id VARCHAR(36) REFERENCES users(id) ON DELETE RESTRICT NOT NULL,
    action VARCHAR(50) NOT NULL, -- 'Confirm' | 'Override' | 'Edit'
    original_classification VARCHAR(50) NOT NULL,
    corrected_classification VARCHAR(50) NOT NULL,
    corrected_rules JSONB DEFAULT '[]'::jsonb NOT NULL,
    reason TEXT NOT NULL,
    approval_status VARCHAR(50) DEFAULT 'approved' NOT NULL,
    model_version VARCHAR(100) DEFAULT 'sentinel-sif-v1' NOT NULL,
    dataset_version VARCHAR(100) DEFAULT 'synthetic_oil_gas_v1' NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now()) NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_feedback_report_id ON feedback_log(report_id);
CREATE INDEX IF NOT EXISTS idx_feedback_reviewer_id ON feedback_log(reviewer_id);

-- 6. Create Embeddings Table with pgvector
CREATE TABLE IF NOT EXISTS embeddings (
    id VARCHAR(36) PRIMARY KEY DEFAULT uuid_generate_v4()::text,
    report_id VARCHAR(36) UNIQUE REFERENCES reports(id) ON DELETE CASCADE NOT NULL,
    embedding vector(384) NOT NULL, -- 384 dimensions for all-MiniLM-L6-v2
    embedding_model VARCHAR(100) DEFAULT 'all-MiniLM-L6-v2' NOT NULL,
    embedding_dimension INT DEFAULT 384 NOT NULL,
    source_type VARCHAR(50) NOT NULL,
    feedback_status VARCHAR(50) DEFAULT 'unreviewed' NOT NULL, -- 'unreviewed' | 'approved'
    reviewer_id VARCHAR(36) REFERENCES users(id) ON DELETE SET NULL,
    corrected_classification VARCHAR(50),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now()) NOT NULL
);

-- Cosine distance HNSW vector index for low-latency precedent retrieval
CREATE INDEX IF NOT EXISTS idx_embeddings_vector_hnsw ON embeddings USING hnsw (embedding vector_cosine_ops);
CREATE INDEX IF NOT EXISTS idx_embeddings_feedback_status ON embeddings(feedback_status);

-- 7. Create Datasets Registry Table
CREATE TABLE IF NOT EXISTS datasets (
    id VARCHAR(36) PRIMARY KEY DEFAULT uuid_generate_v4()::text,
    dataset_id VARCHAR(100) UNIQUE NOT NULL,
    dataset_name VARCHAR(255) NOT NULL,
    company VARCHAR(255) NOT NULL,
    country VARCHAR(100) NOT NULL,
    sector VARCHAR(100) NOT NULL,
    source_type VARCHAR(50) NOT NULL,
    row_count INT DEFAULT 0 NOT NULL,
    status VARCHAR(50) DEFAULT 'ready' NOT NULL,
    metadata_json JSONB NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now()) NOT NULL
);

-- 8. Create Model Versions Table
CREATE TABLE IF NOT EXISTS model_versions (
    id VARCHAR(36) PRIMARY KEY DEFAULT uuid_generate_v4()::text,
    model_name VARCHAR(255) NOT NULL,
    version VARCHAR(50) NOT NULL,
    base_dataset_ids JSONB NOT NULL,
    model_type VARCHAR(100) NOT NULL,
    hyperparameters_json JSONB NOT NULL,
    metrics_json JSONB NOT NULL,
    artifact_path VARCHAR(500) NOT NULL,
    is_active BOOLEAN DEFAULT FALSE NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now()) NOT NULL
);

-- 9. Create System Audit Events Table
CREATE TABLE IF NOT EXISTS audit_events (
    id VARCHAR(36) PRIMARY KEY DEFAULT uuid_generate_v4()::text,
    user_id VARCHAR(36) REFERENCES users(id) ON DELETE SET NULL,
    action VARCHAR(100) NOT NULL,
    resource_type VARCHAR(100) NOT NULL,
    resource_id VARCHAR(100),
    details_json JSONB DEFAULT '{}'::jsonb NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now()) NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_audit_events_created_at ON audit_events(created_at DESC);
