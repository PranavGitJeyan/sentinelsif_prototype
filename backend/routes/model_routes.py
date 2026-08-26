import os
import json
from typing import List, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from backend.database import get_db
from backend.models import User, DatasetRecord, ModelVersion, AuditEvent
from backend.schemas import (
    DatasetInfo,
    ModelVersionInfo,
    TrainModelRequest,
    TrainModelResponse
)
from backend.auth import require_hse_officer, require_admin
from backend.ml.baseline import train_sif_classifier

router = APIRouter(prefix="/api", tags=["Datasets & Models"])

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "data")

@router.get("/datasets", response_model=List[DatasetInfo])
@router.get("/models/datasets", response_model=List[DatasetInfo])
async def list_datasets(
    current_user: User = Depends(require_hse_officer),
    db: AsyncSession = Depends(get_db)
):
    """
    Returns the explicit dataset registry with complete provenance metadata.
    Never silently mixes datasets.
    """
    datasets = []

    # 1. Brazil Proxy
    brazil_meta_file = os.path.join(DATA_DIR, "brazil", "metadata.json")
    if os.path.exists(brazil_meta_file):
        with open(brazil_meta_file, "r", encoding="utf-8") as f:
            meta = json.load(f)
            datasets.append(DatasetInfo(
                dataset_id=meta["dataset_id"],
                dataset_name=meta["dataset_name"],
                company=meta["company"],
                country=meta["country"],
                sector=meta["sector"],
                source_type=meta["source_type"],
                row_count=meta["row_count"],
                status="ready",
                metadata=meta
            ))

    # 2. Synthetic Scenarios
    syn_meta_file = os.path.join(DATA_DIR, "synthetic", "metadata.json")
    if os.path.exists(syn_meta_file):
        with open(syn_meta_file, "r", encoding="utf-8") as f:
            meta = json.load(f)
            datasets.append(DatasetInfo(
                dataset_id=meta["dataset_id"],
                dataset_name=meta["dataset_name"],
                company=meta["company"],
                country=meta["country"],
                sector=meta["sector"],
                source_type=meta["source_type"],
                row_count=meta["row_count"],
                status="ready",
                metadata=meta
            ))

    # 3. Oil India Real (not_supplied)
    india_meta_file = os.path.join(DATA_DIR, "india", "oil_india", "metadata.json")
    if os.path.exists(india_meta_file):
        with open(india_meta_file, "r", encoding="utf-8") as f:
            meta = json.load(f)
            datasets.append(DatasetInfo(
                dataset_id=meta["dataset_id"],
                dataset_name=meta["dataset_name"],
                company=meta["company"],
                country=meta["country"],
                sector=meta["sector"],
                source_type=meta["source_type"],
                row_count=meta["row_count"],
                status=meta.get("status", "not_supplied"),
                metadata=meta
            ))

    return datasets


@router.get("/models", response_model=List[ModelVersionInfo])
@router.get("/models/versions", response_model=List[ModelVersionInfo])
async def list_models(
    current_user: User = Depends(require_hse_officer),
    db: AsyncSession = Depends(get_db)
):
    """Returns all registered and trained model versions with active status."""
    stmt = select(ModelVersion).order_by(ModelVersion.created_at.desc())
    result = await db.execute(stmt)
    models = result.scalars().all()

    items = []
    for m in models:
        items.append(ModelVersionInfo(
            id=m.id,
            model_name=m.model_name,
            version=m.version,
            base_dataset_ids=json.loads(m.base_dataset_ids) if m.base_dataset_ids else [],
            model_type=m.model_type,
            hyperparameters=json.loads(m.hyperparameters_json) if m.hyperparameters_json else {},
            metrics=json.loads(m.metrics_json) if m.metrics_json else {},
            is_active=m.is_active,
            created_at=m.created_at
        ))

    return items


@router.post("/models/train", response_model=TrainModelResponse)
async def train_model(
    payload: TrainModelRequest,
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
):
    """
    Triggers explicit model training on selected dataset IDs.
    Restricted strictly to Administrator role.
    """
    if not payload.selected_dataset_ids:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Must specify at least one dataset ID for training."
        )

    try:
        manifest = train_sif_classifier(
            target_name=payload.model_target,
            dataset_ids=payload.selected_dataset_ids,
            random_seed=payload.random_seed or 42
        )

        # Deactivate older models of same target
        # Record new model in DB
        new_model = ModelVersion(
            model_name=manifest["model_name"],
            version=manifest["version"],
            base_dataset_ids=json.dumps(manifest["dataset_ids"]),
            model_type=manifest["model_type"],
            hyperparameters_json=json.dumps(manifest["hyperparameters"]),
            metrics_json=json.dumps(manifest["metrics"]),
            artifact_path=f"models/{manifest['model_name']}_v1/model_pipeline.joblib",
            is_active=True
        )
        db.add(new_model)

        # Audit event
        audit = AuditEvent(
            user_id=current_user.id,
            action="model_training",
            resource_type="model",
            resource_id=manifest["model_name"],
            details_json=json.dumps(manifest["metrics"])
        )
        db.add(audit)
        await db.commit()

        return TrainModelResponse(
            status="success",
            model_name=manifest["model_name"],
            version=manifest["version"],
            dataset_ids=manifest["dataset_ids"],
            metrics=manifest["metrics"],
            message=f"Model {manifest['model_name']} trained successfully on {manifest['dataset_ids']}."
        )

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Model training failed: {str(e)}"
        )


@router.get("/audit")
async def list_audit_events(
    limit: int = 50,
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
):
    """Returns system audit log for HSE compliance and governance. Admin only."""
    stmt = select(AuditEvent).order_by(AuditEvent.created_at.desc()).limit(limit)
    result = await db.execute(stmt)
    events = result.scalars().all()

    return [{
        "id": e.id,
        "user_id": e.user_id,
        "action": e.action,
        "resource_type": e.resource_type,
        "resource_id": e.resource_id,
        "details": json.loads(e.details_json) if e.details_json else {},
        "created_at": e.created_at
    } for e in events]
