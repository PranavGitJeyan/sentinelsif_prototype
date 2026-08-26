# SentinelSIF: AI/NLP Safety Precursor Intelligence System

> **Oil India Limited — Smart India Hackathon Problem Statement 165**  
> *"AI/NLP Engine to Detect Serious Injury & Fatality (SIF) Precursors in OIL’s Unsafe-Act/Unsafe-Condition and Near-Miss Reports."*

---

## 📌 Executive Summary

**SentinelSIF** is an industrial-grade, full-stack safety intelligence platform engineered specifically for **Oil India Limited (OIL)** and upstream oil & gas operations. It ingests free-text and PDF incident / near-miss reports, performs **zero-hallucination verbatim evidence extraction**, applies **deterministic safety guardrails**, maps hazards to the **6 challenge-specified IOGP Life-Saving Rules**, surfaces recurring precursor patterns, and maintains a strict **Human-in-the-Loop (HITL) review queue**.

---

## 🛡️ Core Architectural Pillars & Safety Mandates

```
                     ┌────────────────────────────────────────────────────────┐
                     │                 Industrial Safety Input                │
                     │          (Plain Text / Scanned PDF Upload)             │
                     └──────────────────────────┬─────────────────────────────┘
                                                │
                                                ▼
                     ┌────────────────────────────────────────────────────────┐
                     │          Domain Jargon Normalization & Preprocessing   │
                     │  (32 Oilfield Terms: PTW, LOTO, BOP, bleed-off, etc.)  │
                     └──────────────────────────┬─────────────────────────────┘
                                                │
                                                ▼
                     ┌────────────────────────────────────────────────────────┐
                     │        Zero-Shot LLM Reasoning (Gemini 2.5 Flash)      │
                     │     - Pydantic v2 Structured Output JSON Schema        │
                     │     - 1 Error-Correcting Self-Repair Retry             │
                     │     - Deterministic Fallback Engine (Zero Downtime)    │
                     └──────────────────────────┬─────────────────────────────┘
                                                │
                                                ▼
                     ┌────────────────────────────────────────────────────────┐
                     │          Deterministic Safety Guardrails Layer         │
                     │  1. Energy Isolation + Missing LOTO ➔ NEVER Non-SIF    │
                     │  2. Confined Space + Missing Gas Test ➔ NEVER Non-SIF  │
                     │  3. Pressure Line / Manifold ➔ Energy Iso + Line-Fire  │
                     │  4. Suspended Crane Load ➔ Safe Lifting + Line-Fire    │
                     │  5. Verbatim Evidence Verification (Exact Substring)   │
                     │  6. 6-Rule IOGP Enclosure (Rejects Extra Rules)        │
                     │  7. Precedent Cosine Retrieval & Conflict Detection    │
                     └──────────────────────────┬─────────────────────────────┘
                                                │
                                                ▼
                     ┌────────────────────────────────────────────────────────┐
                     │             Conservative Safety Rollup Policy          │
                     │     [SIF] + [Review] ➔ SIF-Potential (Binary Metric)   │
                     │         [Non-SIF] ➔ Non-SIF Potential                  │
                     └──────────────────────────┬─────────────────────────────┘
                                                │
                                                ▼
                     ┌────────────────────────────────────────────────────────┐
                     │       Human-in-the-Loop (HSE Officer Review Queue)     │
                     │     - Confirm / Override / Edit                        │
                     │     - Immediate Precedent Embedding Feedback Loop      │
                     └────────────────────────────────────────────────────────┘
```

---

## ⚖️ Data Provenance & Transparency Statement

In strict adherence to ethical AI engineering standards, **SentinelSIF** enforces zero ambiguity regarding dataset origins:

1. **Brazilian Industrial Proxy Dataset (`data/brazil/incidents.csv`)**:
   - 425 historical public incident records from general industrial / mining / manufacturing operations in Brazil.
   - Used **strictly as a baseline proxy** for machine learning validation and data pipeline demonstration.
   - **NEVER** presented or misrepresented as Indian or Oil India Limited proprietary records.

2. **Synthetic Indian Oil & Gas Upstream Scenarios (`data/synthetic/oil_gas_scenarios.csv`)**:
   - 12 authentic scenarios crafted using real upstream terminology from Assam and Rajasthan oilfields (*Digboi, Duliajan, Moran, Baghjan, Jaisalmer*).
   - Visibly watermarked across all UI cards and JSON outputs: `SYNTHETIC DEMONSTRATION DATA — NOT AN ACTUAL OIL INDIA INCIDENT`.

3. **Proprietary Oil India Limited Data (`data/india/oil_india/`)**:
   - Documented in `metadata.json` with status `"not_supplied"`.
   - The platform is architected to seamlessly ingest OIL's real historical logs when provided in production without altering model interfaces.

---

## 🎯 6 Challenge-Specified IOGP Life-Saving Rules

The system restricts hazard mapping strictly to the 6 rules specified in Problem Statement 165:

| IOGP Life-Saving Rule | Primary Oilfield Application | Critical Barrier / Trigger |
| :--- | :--- | :--- |
| **`Energy Isolation`** | Flange breaking, manifold bleeding, LOTO | Zero energy state verification, lock & tag |
| **`Work at Height`** | Derrick climbing, scaffold platforms | 100% tie-off, certified harnesses, inspect clips |
| **`Line of Fire`** | High-pressure wash pipes, suspended pipe, whip checks | Positioning out of trajectory, barricading |
| **`Confined Space`** | Mud pits, separator drums, crude storage tanks | Atmospheric testing ($O_2, H_2S, LEL$), attendant standby |
| **`Hot Work`** | Welding, torch cutting near wellheads / battery | Hot work permit, spark containment, gas sniffing |
| **`Safe Mechanical Lifting`**| Rig cranes, hoist winches, BOP handling | Rigging inspection, exclusion zone, lift plan |

*Any rule generated outside these 6 is automatically rejected by deterministic guardrails and flagged for human review.*

---

## 📐 Scientific & Regulatory Grounding

SentinelSIF is built upon foundational principles of safety science and modern safety engineering:
- **Heinrich's Accident Triangle (1931) & Frank Bird (1966)**: Incident pyramids illustrate that severe injuries share precursors with near-misses.
- **Dekker & Conklin Human and Organizational Performance (HOP)**: Safety is not merely the absence of events, but the presence of robust, verified defenses and capacity.
- **IOGP Report 459 & 459-1 (2018)**: Standardized International Association of Oil & Gas Producers Life-Saving Rules.
- **Campbell Institute SIF Prevention Framework**: Distinguishing high-potential precursors from low-severity events based on uncontrolled high-energy exchange.

---

## 🚀 Quickstart Guide

### Prerequisites
- Python 3.10+ (Tested on Python 3.13)
- Node.js 18+ and npm
- (Optional) Google Gemini API Key (system includes deterministic offline fallback)

### 1. Clone & Setup Backend
```bash
# Install Python dependencies
pip install -r requirements.txt

# Bootstrap database, default accounts, synthetic records & baseline models
python backend/bootstrap_admin.py
```

### 2. Start Backend Server
```bash
uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload
```
API Documentation will be available at `http://localhost:8000/docs`.

### 3. Start Frontend Dashboard
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173` in your browser.

---

## 🔑 Default Credentials & Roles

| Role | Email | Default Password | Permissions |
| :--- | :--- | :--- | :--- |
| **Admin** | `admin@oilindia.in` | `Admin@Sentinel2026!` | Model Retraining, Audit Logs, Full Access |
| **HSE Officer** | `officer@oilindia.in` | `Officer@Sentinel2026!` | Report Ingestion, Safety Dashboard, Review Queue |

*Public user signup (`/api/auth/signup`) is strictly restricted to role `hse_officer` to prevent privilege escalation.*

---

## 🗄️ PostgreSQL / Supabase Setup with pgvector

To deploy with Supabase or managed PostgreSQL:

1. Create a Supabase project at [supabase.com](https://supabase.com).
2. Open the SQL Editor in Supabase and execute the migration script:
   ```sql
   -- Found in migrations/supabase_schema.sql
   CREATE EXTENSION IF NOT EXISTS vector;
   -- Runs tables, foreign keys, pgvector cosine index (HNSW/IVFFlat), and RLS policies
   ```
3. Set your production database URL in `.env`:
   ```env
   DATABASE_URL=postgresql+asyncpg://postgres:[PASSWORD]@[HOST]:5432/postgres
   ```

---

## 🧪 Automated Testing & Verification

SentinelSIF includes a test suite covering all 27 user acceptance criteria:

```bash
# Run complete test suite
python -m pytest tests/ -v
```

### Test Coverage Highlights:
- ✅ **Empty / Overlong Report Handling**: HTTP 422 validation.
- ✅ **Authentication & Authorization**: 401 unauthenticated, 403 non-admin forbidden.
- ✅ **Deterministic Guardrails**: 100% enforcement of LOTO and Confined Space escalation.
- ✅ **Verbatim Extraction**: Rejection of hallucinated evidence quotes.
- ✅ **Conservative Safety Rollup**: Review maps to SIF-potential in all KPI aggregations.
- ✅ **Precedent Retrieval**: Cosine similarity conflict surfacing.
- ✅ **PDF Extraction**: Magic-byte `%PDF-` validation and password error handling.
- ✅ **Security**: Bcrypt password hashing, rate limiting, and CORS allowlisting.

---

## 📦 Deployment Manifests

- **Backend (Render)**: Configured via `render.yaml` with zero-downtime health check `/health`.
- **Frontend (Vercel)**: Configured via `frontend/vercel.json` with SPA routing rewrites.
- **Environment Template**: Clean `.env.example` provided.

---

## ⚠️ Known Limitations & Future Roadmap

1. **OCR for Scanned Hand-Written Logsheets**: Current PDF parser extracts digital text and vector streams (`pypdf`). Integrating Tesseract / Google Cloud Vision OCR for handwritten field logbooks is scheduled for Phase 8.
2. **Multi-Lingual Indic NLP**: Indian oilfield reports often mix Assamese, Hindi, and English (e.g. *jugaad*, *thika worker*). Extending fine-tuned multilingual embeddings (e.g., IndicBERT) will further enhance vernacular nuance.
3. **Automated PTW Integration**: Direct bi-directional webhook connectors for SAP EHS and OIL's electronic Permit-to-Work systems.

---

## 📄 License
Developed for the **Smart India Hackathon (SIH)** — Problem Statement 165 (Oil India Limited).
