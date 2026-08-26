from typing import List, Dict, Any
from collections import Counter
from datetime import datetime
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload
from backend.database import get_db
from backend.models import User, Report, ExtractedResult, FeedbackLog
from backend.schemas import (
    DashboardKPIs,
    RuleDistributionItem,
    PrecursorDensityItem,
    BarrierRankingItem
)
from backend.auth import require_hse_officer
from backend.safety.rules import ALLOWED_IOGP_RULES

router = APIRouter(prefix="/api/dashboard", tags=["Dashboard"])

@router.get("", response_model=DashboardKPIs)
@router.get("/kpis", response_model=DashboardKPIs)
async def get_dashboard_kpis(
    current_user: User = Depends(require_hse_officer),
    db: AsyncSession = Depends(get_db)
):
    """
    Returns high-level HSE dashboard KPIs.
    MANDATORY RULE: SIF-potential count ALWAYS includes 'Review' records.
    """
    stmt = select(Report).options(
        selectinload(Report.extracted_result),
        selectinload(Report.feedback_entries)
    )
    result = await db.execute(stmt)
    reports = result.scalars().all()

    total_reports = len(reports)
    sif_potential_count = 0
    non_sif_potential_count = 0
    review_pending_count = 0
    fallback_count = 0
    synthetic_count = 0
    real_proxy_count = 0
    rule_counter = Counter()

    for r in reports:
        if r.source_type == "synthetic":
            synthetic_count += 1
        elif r.source_type == "real_public_proxy":
            real_proxy_count += 1

        ext = r.extracted_result
        if not ext:
            continue

        if ext.final_decision_source == "fallback" or ext.extraction_failed:
            fallback_count += 1

        if ext.review_required:
            review_pending_count += 1

        # Check human override if present
        effective_bucket = ext.binary_bucket
        if r.feedback_entries:
            last_fb = r.feedback_entries[-1]
            if last_fb.action in ["Override", "Edit"]:
                if last_fb.corrected_classification in ["SIF", "Review"]:
                    effective_bucket = "SIF-potential"
                else:
                    effective_bucket = "Non-SIF-potential"

        if effective_bucket == "SIF-potential":
            sif_potential_count += 1
        else:
            non_sif_potential_count += 1

        if ext.primary_iogp_rule and ext.primary_iogp_rule in ALLOWED_IOGP_RULES:
            rule_counter[ext.primary_iogp_rule] += 1

    top_rule = rule_counter.most_common(1)[0][0] if rule_counter else None

    return DashboardKPIs(
        total_reports=total_reports,
        sif_potential_count=sif_potential_count,
        non_sif_potential_count=non_sif_potential_count,
        review_pending_count=review_pending_count,
        top_life_saving_rule=top_rule,
        fallback_count=fallback_count,
        synthetic_count=synthetic_count,
        real_proxy_count=real_proxy_count
    )


@router.get("/rules", response_model=List[RuleDistributionItem])
async def get_rule_distribution(
    current_user: User = Depends(require_hse_officer),
    db: AsyncSession = Depends(get_db)
):
    """
    Returns breakdown across the 6 challenge-specified IOGP Life-Saving Rules.
    """
    stmt = select(ExtractedResult)
    result = await db.execute(stmt)
    extractions = result.scalars().all()

    rule_counts = {r: 0 for r in sorted(list(ALLOWED_IOGP_RULES))}
    total_assigned = 0

    for ext in extractions:
        if ext.primary_iogp_rule and ext.primary_iogp_rule in rule_counts:
            rule_counts[ext.primary_iogp_rule] += 1
            total_assigned += 1

    items = []
    for rule_name, count in rule_counts.items():
        pct = round((count / total_assigned * 100), 1) if total_assigned > 0 else 0.0
        items.append(RuleDistributionItem(
            rule_name=rule_name,
            count=count,
            percentage=pct
        ))

    items.sort(key=lambda x: x.count, reverse=True)
    return items


@router.get("/precursors")
@router.get("/precursor-density")
async def get_precursor_analytics(
    current_user: User = Depends(require_hse_officer),
    db: AsyncSession = Depends(get_db)
):
    """
    Returns precursor density by activity & location with denominator and low sample warnings.
    Also returns failed barrier rankings and monthly trend.
    """
    stmt = select(Report).options(selectinload(Report.extracted_result))
    result = await db.execute(stmt)
    reports = result.scalars().all()

    activity_totals = Counter()
    activity_sifs = Counter()
    location_totals = Counter()
    location_sifs = Counter()
    barrier_counts = Counter()
    barrier_energy = {}
    time_series = Counter()

    for r in reports:
        ext = r.extracted_result
        if not ext:
            continue

        act = ext.activity or "General Operations"
        loc = ext.location or "Operational Site"
        is_sif = (ext.binary_bucket == "SIF-potential")

        activity_totals[act] += 1
        location_totals[loc] += 1
        if is_sif:
            activity_sifs[act] += 1
            location_sifs[loc] += 1

        if ext.failed_barrier and ext.failed_barrier != "None":
            barrier_counts[ext.failed_barrier] += 1
            barrier_energy[ext.failed_barrier] = ext.energy_source

        if r.created_at:
            month_str = r.created_at.strftime("%Y-%m")
            time_series[month_str] += 1

    # Precursor density by activity
    activity_density = []
    for act, total in activity_totals.items():
        sif_cnt = activity_sifs[act]
        density = round(sif_cnt / total, 3) if total > 0 else 0.0
        activity_density.append({
            "category_name": act,
            "precursor_count": sif_cnt,
            "total_reports": total,
            "precursor_density": density,
            "sample_size_warning": total < 3
        })
    activity_density.sort(key=lambda x: (x["precursor_density"], x["precursor_count"]), reverse=True)

    # Precursor density by location
    location_density = []
    for loc, total in location_totals.items():
        sif_cnt = location_sifs[loc]
        density = round(sif_cnt / total, 3) if total > 0 else 0.0
        location_density.append({
            "category_name": loc,
            "precursor_count": sif_cnt,
            "total_reports": total,
            "precursor_density": density,
            "sample_size_warning": total < 3
        })
    location_density.sort(key=lambda x: (x["precursor_density"], x["precursor_count"]), reverse=True)

    # Barrier rankings
    barrier_rankings = []
    for b, cnt in barrier_counts.most_common(8):
        barrier_rankings.append({
            "barrier_name": b,
            "failure_count": cnt,
            "primary_energy": barrier_energy.get(b, "mechanical")
        })

    # Time series
    trend = [{"date": k, "count": v} for k, v in sorted(time_series.items())]

    return {
        "activity_density": activity_density,
        "location_density": location_density,
        "barrier_rankings": barrier_rankings,
        "trend_over_time": trend
    }
