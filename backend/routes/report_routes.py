import json
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form, Header, Request
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload
from backend.database import get_db
from backend.models import User, Report, ExtractedResult, FeedbackLog, EmbeddingRecord, AuditEvent
from backend.schemas import (
    ReportCreate,
    ReportDetailResponse,
    ReportSummaryResponse,
    FeedbackCreate,
    FeedbackResponse,
    ExtractedResultResponse
)
from backend.auth import get_current_user, require_hse_officer
from backend.safety.gemini_pipeline import extract_sif_analysis
from backend.pdf_processor import validate_and_extract_pdf_text
from backend.vector_service import vector_service

router = APIRouter(prefix="/api/reports", tags=["Reports"])

@router.post("", response_model=ReportDetailResponse, status_code=status.HTTP_201_CREATED)
async def create_report(
    request: Request,
    x_gemini_api_key: Optional[str] = Header(None, alias="X-Gemini-API-Key"),
    current_user: User = Depends(require_hse_officer),
    db: AsyncSession = Depends(get_db)
):
    """
    Ingests an industrial safety report as either:
    1. Plain text pasted into JSON body (raw_text, text, incident_text, description, narrative).
    2. Multipart form data with text or PDF file upload.
    """
    content_type = request.headers.get("content-type", "").lower()
    text_content = ""
    resolved_source_type = "manual_paste"
    resolved_country = "India"
    resolved_company = "Oil India Limited context"
    resolved_sector = "Oil and Gas"

    # Resolve custom API key from headers, body, or form
    custom_gemini_key = (
        request.headers.get("x-gemini-api-key") or
        request.headers.get("x-gemini-key") or
        request.headers.get("x-api-key") or
        request.headers.get("gemini-api-key") or
        x_gemini_api_key or
        request.query_params.get("api_key")
    )

    # Case A: JSON Payload
    if "application/json" in content_type:
        try:
            body = await request.json()
        except Exception:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Malformed JSON body received."
            )
        
        text_content = (
            body.get("raw_text") or 
            body.get("text") or 
            body.get("incident_text") or 
            body.get("description") or 
            body.get("narrative") or 
            ""
        ).strip()
        resolved_source_type = body.get("source_type") or "manual_paste"
        resolved_country = body.get("country") or "India"
        resolved_company = body.get("company_context") or "Oil India Limited context"
        resolved_sector = body.get("sector") or "Oil and Gas"
        if not custom_gemini_key:
            custom_gemini_key = body.get("api_key") or body.get("gemini_api_key") or body.get("apiKey")

    # Case B: Multipart Form Data (PDF File or Form fields)
    elif "multipart/form-data" in content_type or "application/x-www-form-urlencoded" in content_type:
        try:
            form = await request.form()
        except Exception:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Malformed form data received."
            )

        file_item = form.get("file")
        if file_item and hasattr(file_item, "read") and getattr(file_item, "filename", None):
            file_bytes = await file_item.read()
            text_content = validate_and_extract_pdf_text(file_bytes, filename=file_item.filename or "report.pdf")
            resolved_source_type = "pdf_upload"
        else:
            text_content = (
                form.get("raw_text") or 
                form.get("text") or 
                form.get("incident_text") or 
                form.get("description") or 
                form.get("narrative") or 
                ""
            ).strip()
            resolved_source_type = form.get("source_type") or "manual_paste"
        
        resolved_country = form.get("country") or "India"
        resolved_company = form.get("company_context") or "Oil India Limited context"
        resolved_sector = form.get("sector") or "Oil and Gas"
        if not custom_gemini_key:
            custom_gemini_key = form.get("api_key") or form.get("gemini_api_key") or form.get("apiKey")

    # Case C: Raw Body Fallback
    else:
        raw_bytes = await request.body()
        raw_str = raw_bytes.decode("utf-8", errors="ignore").strip()
        if raw_str.startswith("{") and raw_str.endswith("}"):
            try:
                body = json.loads(raw_str)
                text_content = (
                    body.get("raw_text") or 
                    body.get("text") or 
                    body.get("incident_text") or 
                    body.get("description") or 
                    ""
                ).strip()
                resolved_source_type = body.get("source_type") or "manual_paste"
                resolved_country = body.get("country") or "India"
                resolved_company = body.get("company_context") or "Oil India Limited context"
                resolved_sector = body.get("sector") or "Oil and Gas"
            except Exception:
                text_content = raw_str
        else:
            text_content = raw_str

    if not text_content or not text_content.strip():
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="No report content provided. Please provide text in JSON body or upload a PDF file."
        )

    if len(text_content.strip()) < 10:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Incident narrative is too short (minimum 10 characters required)."
        )

    if len(text_content.strip()) > 15000:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Incident narrative is too long (maximum 15,000 characters allowed)."
        )

    # 1. Retrieve approved precedents for context and conflict detection
    precedents = await vector_service.find_precedents(db, text_content, top_k=3, threshold=0.65)

    has_key = bool(custom_gemini_key and str(custom_gemini_key).strip())
    print(f"[SentinelSIF-Backend] Ingesting {resolved_source_type} report. Custom Gemini API key attached: {has_key}")

    # 2. Run extraction pipeline (LLM + retry + fallback + guardrails)
    analysis = extract_sif_analysis(
        raw_report_text=text_content,
        precedents=precedents,
        api_key=custom_gemini_key
    )

    # 3. Create Report in DB
    report = Report(
        raw_text=text_content,
        source_type=resolved_source_type,
        country=resolved_country,
        company_context=resolved_company,
        sector=resolved_sector,
        status="processed"
    )
    db.add(report)
    await db.commit()
    await db.refresh(report)

    # 4. Create ExtractedResult in DB
    extracted = ExtractedResult(
        report_id=report.id,
        internal_classification=analysis["internal_classification"],
        binary_bucket=analysis["binary_bucket"],
        primary_iogp_rule=analysis.get("primary_iogp_rule"),
        secondary_iogp_rules=json.dumps(analysis.get("secondary_iogp_rules", [])),
        energy_source=analysis.get("energy_source", "unknown"),
        control_failure=analysis.get("control_failure", "unclear"),
        hazard_source=analysis.get("hazard_source", "General operational condition"),
        failed_barrier=analysis.get("failed_barrier", "Procedural / physical safeguard"),
        worker_exposure=analysis.get("worker_exposure", "Personnel in line of fire / vicinity"),
        potential_consequence=analysis.get("potential_consequence", "Severe injury / fatality potential"),
        activity=analysis.get("activity", "General Operations"),
        location=analysis.get("location", "Operational Site"),
        evidence_quote=analysis.get("evidence_quote", ""),
        reasoning_summary=analysis.get("reasoning_summary", "Automated analysis"),
        confidence=analysis.get("confidence", 0.5),
        review_required=analysis.get("review_required", False),
        extraction_failed=analysis.get("extraction_failed", False),
        final_decision_source=analysis.get("final_decision_source", "llm"),
        guardrail_notes=json.dumps(analysis.get("guardrail_notes", [])),
        model_version="sentinel-sif-v1"
    )
    db.add(extracted)

    # 5. Store Embedding Record
    emb_vec = vector_service.generate_embedding(text_content)
    emb_record = EmbeddingRecord(
        report_id=report.id,
        embedding_json=json.dumps(emb_vec),
        embedding_model="all-MiniLM-L6-v2",
        embedding_dimension=len(emb_vec),
        source_type=resolved_source_type,
        feedback_status="unreviewed"
    )
    db.add(emb_record)

    # 6. Audit Event
    audit = AuditEvent(
        user_id=current_user.id,
        action="report_ingestion",
        resource_type="report",
        resource_id=report.id,
        details_json=json.dumps({
            "source_type": resolved_source_type,
            "classification": analysis["internal_classification"],
            "binary_bucket": analysis["binary_bucket"]
        })
    )
    db.add(audit)
    await db.commit()

    # Construct Response
    return ReportDetailResponse(
        id=report.id,
        raw_text=report.raw_text,
        source_type=report.source_type,
        country=report.country,
        company_context=report.company_context,
        sector=report.sector,
        status=report.status,
        created_at=report.created_at,
        extracted_result=ExtractedResultResponse(
            id=extracted.id,
            report_id=extracted.report_id,
            internal_classification=extracted.internal_classification,
            binary_bucket=extracted.binary_bucket,
            primary_iogp_rule=extracted.primary_iogp_rule,
            secondary_iogp_rules=json.loads(extracted.secondary_iogp_rules),
            energy_source=extracted.energy_source,
            control_failure=extracted.control_failure,
            hazard_source=extracted.hazard_source,
            failed_barrier=extracted.failed_barrier,
            worker_exposure=extracted.worker_exposure,
            potential_consequence=extracted.potential_consequence,
            activity=extracted.activity,
            location=extracted.location,
            evidence_quote=extracted.evidence_quote,
            reasoning_summary=extracted.reasoning_summary,
            confidence=extracted.confidence,
            review_required=extracted.review_required,
            extraction_failed=extracted.extraction_failed,
            final_decision_source=extracted.final_decision_source,
            guardrail_notes=json.loads(extracted.guardrail_notes),
            model_version=extracted.model_version,
            created_at=extracted.created_at
        ),
        feedback_entries=[],
        conflict_detected=analysis.get("conflict_detected", False),
        conflicting_precedents=analysis.get("conflicting_precedents", [])
    )


@router.get("", response_model=List[ReportSummaryResponse])
async def list_reports(
    filter_bucket: Optional[str] = None,  # SIF-potential, Non-SIF-potential
    filter_review: Optional[bool] = None,
    source_type: Optional[str] = None,
    current_user: User = Depends(require_hse_officer),
    db: AsyncSession = Depends(get_db)
):
    """
    Returns list of reports sorted conservatively:
    SIF-potential first, then Review pending, then creation date.
    """
    stmt = select(Report).options(
        selectinload(Report.extracted_result),
        selectinload(Report.feedback_entries)
    ).order_by(Report.created_at.desc())

    result = await db.execute(stmt)
    reports = result.scalars().all()

    summaries = []
    for r in reports:
        ext = r.extracted_result
        if not ext:
            continue

        # Check human decision status
        human_decision = "Pending"
        if r.feedback_entries:
            human_decision = r.feedback_entries[-1].action

        # Filter conditions
        if filter_bucket and ext.binary_bucket != filter_bucket:
            continue
        if filter_review is not None and ext.review_required != filter_review:
            continue
        if source_type and r.source_type != source_type:
            continue

        summaries.append(ReportSummaryResponse(
            id=r.id,
            short_text=r.raw_text[:140] + ("..." if len(r.raw_text) > 140 else ""),
            source_type=r.source_type,
            country=r.country,
            company_context=r.company_context,
            internal_classification=ext.internal_classification,
            binary_bucket=ext.binary_bucket,
            primary_iogp_rule=ext.primary_iogp_rule,
            confidence=ext.confidence,
            review_required=ext.review_required,
            human_decision=human_decision,
            created_at=r.created_at
        ))

    # Sort: SIF-potential first, Review pending next, then confidence
    def sort_key(item: ReportSummaryResponse):
        is_sif = 1 if item.binary_bucket == "SIF-potential" else 0
        is_review = 1 if item.review_required else 0
        return (is_sif, is_review, item.confidence)

    summaries.sort(key=sort_key, reverse=True)
    return summaries


@router.get("/{report_id}", response_model=ReportDetailResponse)
async def get_report_detail(
    report_id: str,
    current_user: User = Depends(require_hse_officer),
    db: AsyncSession = Depends(get_db)
):
    """Returns full report detail with 4-section causal analysis and feedback history."""
    stmt = select(Report).where(Report.id == report_id).options(
        selectinload(Report.extracted_result),
        selectinload(Report.feedback_entries).selectinload(FeedbackLog.reviewer)
    )
    result = await db.execute(stmt)
    report = result.scalar_one_or_none()

    if not report:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Report not found."
        )

    ext = report.extracted_result
    ext_resp = None
    if ext:
        ext_resp = ExtractedResultResponse(
            id=ext.id,
            report_id=ext.report_id,
            internal_classification=ext.internal_classification,
            binary_bucket=ext.binary_bucket,
            primary_iogp_rule=ext.primary_iogp_rule,
            secondary_iogp_rules=json.loads(ext.secondary_iogp_rules) if ext.secondary_iogp_rules else [],
            energy_source=ext.energy_source,
            control_failure=ext.control_failure,
            hazard_source=ext.hazard_source,
            failed_barrier=ext.failed_barrier,
            worker_exposure=ext.worker_exposure,
            potential_consequence=ext.potential_consequence,
            activity=ext.activity,
            location=ext.location,
            evidence_quote=ext.evidence_quote,
            reasoning_summary=ext.reasoning_summary,
            confidence=ext.confidence,
            review_required=ext.review_required,
            extraction_failed=ext.extraction_failed,
            final_decision_source=ext.final_decision_source,
            guardrail_notes=json.loads(ext.guardrail_notes) if ext.guardrail_notes else [],
            model_version=ext.model_version,
            created_at=ext.created_at
        )

    feedback_list = []
    for f in report.feedback_entries:
        feedback_list.append(FeedbackResponse(
            id=f.id,
            report_id=f.report_id,
            reviewer_id=f.reviewer_id,
            reviewer_name=f.reviewer.full_name if f.reviewer else "HSE Officer",
            action=f.action,
            original_classification=f.original_classification,
            corrected_classification=f.corrected_classification,
            corrected_rules=json.loads(f.corrected_rules) if f.corrected_rules else [],
            reason=f.reason,
            approval_status=f.approval_status,
            created_at=f.created_at
        ))

    return ReportDetailResponse(
        id=report.id,
        raw_text=report.raw_text,
        source_type=report.source_type,
        country=report.country,
        company_context=report.company_context,
        sector=report.sector,
        status=report.status,
        created_at=report.created_at,
        extracted_result=ext_resp,
        feedback_entries=feedback_list,
        conflict_detected=False,
        conflicting_precedents=[]
    )


@router.post("/{report_id}/feedback", response_model=FeedbackResponse)
async def submit_feedback(
    report_id: str,
    payload: FeedbackCreate,
    current_user: User = Depends(require_hse_officer),
    db: AsyncSession = Depends(get_db)
):
    """
    Submits human officer feedback: Confirm, Override, or Edit.
    Maintains original AI result immutably and logs officer review separately.
    Updates embedding status to 'approved' for precedent retrieval.
    """
    stmt = select(Report).where(Report.id == report_id).options(
        selectinload(Report.extracted_result),
        selectinload(Report.embedding)
    )
    result = await db.execute(stmt)
    report = result.scalar_one_or_none()

    if not report:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Report not found."
        )

    original_class = report.extracted_result.internal_classification if report.extracted_result else "Review"

    # Create immutable feedback entry
    feedback = FeedbackLog(
        report_id=report.id,
        reviewer_id=current_user.id,
        action=payload.action,
        original_classification=original_class,
        corrected_classification=payload.corrected_classification,
        corrected_rules=json.dumps(payload.corrected_rules or []),
        reason=payload.reason.strip(),
        approval_status="approved",
        model_version="sentinel-sif-v1",
        dataset_version="synthetic_oil_gas_v1"
    )
    db.add(feedback)

    # Update embedding approval status
    if report.embedding:
        report.embedding.feedback_status = "approved"
        report.embedding.reviewer_id = current_user.id
        report.embedding.corrected_classification = payload.corrected_classification

    # Audit event
    audit = AuditEvent(
        user_id=current_user.id,
        action="submit_human_review",
        resource_type="report",
        resource_id=report.id,
        details_json=json.dumps({
            "action": payload.action,
            "corrected_classification": payload.corrected_classification
        })
    )
    db.add(audit)
    await db.commit()
    await db.refresh(feedback)

    return FeedbackResponse(
        id=feedback.id,
        report_id=feedback.report_id,
        reviewer_id=feedback.reviewer_id,
        reviewer_name=current_user.full_name,
        action=feedback.action,
        original_classification=feedback.original_classification,
        corrected_classification=feedback.corrected_classification,
        corrected_rules=json.loads(feedback.corrected_rules),
        reason=feedback.reason,
        approval_status=feedback.approval_status,
        created_at=feedback.created_at
    )
