import os
import json
import asyncio
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from backend.database import init_db, AsyncSessionLocal
from backend.models import User, Report, ExtractedResult, EmbeddingRecord, ModelVersion, AuditEvent
from backend.auth import hash_password
from backend.safety.gemini_pipeline import extract_sif_analysis
from backend.vector_service import vector_service
from backend.ml.baseline import train_sif_classifier

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")

async def seed_initial_state(db: AsyncSession):
    """Seeds initial admin, officer accounts, synthetic reports, and trains baseline models."""
    
    # 1. Admin Account
    admin_email = "admin@oilindia.in"
    res = await db.execute(select(User).where(User.email == admin_email))
    admin_user = res.scalar_one_or_none()
    if not admin_user:
        admin_user = User(
            email=admin_email,
            hashed_password=hash_password("Admin@Sentinel2026!"),
            role="admin",
            full_name="OIL Chief Safety Administrator"
        )
        db.add(admin_user)
        print(f"Created default admin account: {admin_email}")

    # 2. HSE Officer Account
    officer_email = "officer@oilindia.in"
    res = await db.execute(select(User).where(User.email == officer_email))
    officer_user = res.scalar_one_or_none()
    if not officer_user:
        officer_user = User(
            email=officer_email,
            hashed_password=hash_password("Officer@Sentinel2026!"),
            role="hse_officer",
            full_name="Pranav Jeyan (OIL HSE Officer)"
        )
        db.add(officer_user)
        print(f"Created default HSE officer account: {officer_email}")

    await db.commit()

    # 3. Seed Synthetic Demonstration Scenarios if DB is empty
    rep_res = await db.execute(select(Report))
    existing_reports = rep_res.scalars().all()
    if len(existing_reports) == 0:
        print("Seeding initial synthetic oilfield demonstration reports...")
        synthetic_csv = os.path.join(DATA_DIR, "synthetic", "oil_gas_scenarios.csv")
        if os.path.exists(synthetic_csv):
            import pandas as pd
            df_syn = pd.read_csv(synthetic_csv)
            for _, row in df_syn.iterrows():
                text = str(row["incident_text"])
                analysis = extract_sif_analysis(raw_report_text=text)

                rep = Report(
                    raw_text=text,
                    source_type="synthetic",
                    country="India",
                    company_context="Oil India Limited context",
                    sector="Oil and Gas",
                    status="processed"
                )
                db.add(rep)
                await db.commit()
                await db.refresh(rep)

                ext = ExtractedResult(
                    report_id=rep.id,
                    internal_classification=analysis["internal_classification"],
                    binary_bucket=analysis["binary_bucket"],
                    primary_iogp_rule=analysis.get("primary_iogp_rule"),
                    secondary_iogp_rules=json.dumps(analysis.get("secondary_iogp_rules", [])),
                    energy_source=analysis.get("energy_source", "unknown"),
                    control_failure=analysis.get("control_failure", "unclear"),
                    hazard_source=analysis.get("hazard_source", "Operational activity"),
                    failed_barrier=analysis.get("failed_barrier", "Procedural barrier"),
                    worker_exposure=analysis.get("worker_exposure", "Personnel exposure"),
                    potential_consequence=analysis.get("potential_consequence", "Potential SIF"),
                    activity=analysis.get("activity", "Maintenance / Drilling"),
                    location=analysis.get("location", "Duliajan Rig Complex"),
                    evidence_quote=analysis.get("evidence_quote", ""),
                    reasoning_summary=analysis.get("reasoning_summary", "Automated analysis"),
                    confidence=analysis.get("confidence", 0.9),
                    review_required=analysis.get("review_required", False),
                    extraction_failed=analysis.get("extraction_failed", False),
                    final_decision_source=analysis.get("final_decision_source", "deterministic_guardrail"),
                    guardrail_notes=json.dumps(analysis.get("guardrail_notes", [])),
                    model_version="sentinel-sif-v1"
                )
                db.add(ext)

                emb = EmbeddingRecord(
                    report_id=rep.id,
                    embedding_json=json.dumps(vector_service.generate_embedding(text)),
                    embedding_model="all-MiniLM-L6-v2",
                    embedding_dimension=384,
                    source_type="synthetic",
                    feedback_status="approved" if analysis["internal_classification"] == "SIF" else "unreviewed",
                    corrected_classification=analysis["internal_classification"]
                )
                db.add(emb)

            await db.commit()
            print("Finished seeding synthetic reports.")

    # 4. Train initial baseline model versions if not already registered
    mod_res = await db.execute(select(ModelVersion))
    models = mod_res.scalars().all()
    if len(models) == 0:
        print("Training baseline ML models for model registry...")
        try:
            # Brazil baseline
            man_brazil = train_sif_classifier("brazil_baseline", ["brazil_proxy_v1"])
            db.add(ModelVersion(
                model_name="brazil_baseline",
                version="1.0.0",
                base_dataset_ids=json.dumps(["brazil_proxy_v1"]),
                model_type="TF-IDF + Balanced Logistic Regression",
                hyperparameters_json=json.dumps(man_brazil["hyperparameters"]),
                metrics_json=json.dumps(man_brazil["metrics"]),
                artifact_path="models/brazil_baseline_v1/model_pipeline.joblib",
                is_active=False
            ))

            # India adapted
            man_india = train_sif_classifier("india_adapted", ["synthetic_oil_gas_v1"])
            db.add(ModelVersion(
                model_name="india_adapted",
                version="1.0.0",
                base_dataset_ids=json.dumps(["synthetic_oil_gas_v1"]),
                model_type="TF-IDF + Balanced Logistic Regression",
                hyperparameters_json=json.dumps(man_india["hyperparameters"]),
                metrics_json=json.dumps(man_india["metrics"]),
                artifact_path="models/india_adapted_v1/model_pipeline.joblib",
                is_active=False
            ))

            # Brazil + India combined
            man_comb = train_sif_classifier("brazil_india_combined", ["brazil_proxy_v1", "synthetic_oil_gas_v1"])
            db.add(ModelVersion(
                model_name="brazil_india_combined",
                version="1.0.0",
                base_dataset_ids=json.dumps(["brazil_proxy_v1", "synthetic_oil_gas_v1"]),
                model_type="TF-IDF + Balanced Logistic Regression",
                hyperparameters_json=json.dumps(man_comb["hyperparameters"]),
                metrics_json=json.dumps(man_comb["metrics"]),
                artifact_path="models/brazil_india_combined_v1/model_pipeline.joblib",
                is_active=True
            ))

            await db.commit()
            print("Model training and registration complete!")
        except Exception as e:
            print(f"Model initialization error: {e}")

if __name__ == "__main__":
    async def main():
        await init_db()
        async with AsyncSessionLocal() as session:
            await seed_initial_state(session)
    asyncio.run(main())
