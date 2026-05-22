"""
FakeProof AI — Dashboard API Routes
Provides aggregated statistics and trend data for the dashboard.
"""

import uuid
from datetime import datetime, timedelta, timezone
from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_

from app.core.database import get_db
from app.core.security import get_current_user_id
from app.models.claim import Claim, ClaimType
from app.models.analysis import AnalysisResult, RiskLevel
from app.schemas.schemas import DashboardStats, DashboardTrendsResponse, TrendDataPoint

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/stats", response_model=DashboardStats)
async def get_dashboard_stats(
    current_user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """
    Get aggregated KPI statistics for the dashboard.
    Returns counts, rates, and averages across all analyzed claims.
    """
    user_uuid = uuid.UUID(current_user_id)

    # Base query for user's claims
    base_claims = select(Claim).where(Claim.user_id == user_uuid)

    # Total claims
    total_claims = (await db.execute(
        select(func.count(Claim.id)).where(Claim.user_id == user_uuid)
    )).scalar() or 0

    # Total analyzed (have analysis result)
    total_analyzed = (await db.execute(
        select(func.count(AnalysisResult.id))
        .join(Claim, AnalysisResult.claim_id == Claim.id)
        .where(Claim.user_id == user_uuid)
    )).scalar() or 0

    # Fraud detected (flagged)
    fraud_detected = (await db.execute(
        select(func.count(AnalysisResult.id))
        .join(Claim, AnalysisResult.claim_id == Claim.id)
        .where(Claim.user_id == user_uuid, AnalysisResult.is_flagged == True)
    )).scalar() or 0

    # Risk level counts
    async def count_risk(level: RiskLevel) -> int:
        return (await db.execute(
            select(func.count(AnalysisResult.id))
            .join(Claim, AnalysisResult.claim_id == Claim.id)
            .where(Claim.user_id == user_uuid, AnalysisResult.risk_level == level)
        )).scalar() or 0

    critical_cases = await count_risk(RiskLevel.critical)
    high_cases = await count_risk(RiskLevel.high)
    medium_cases = await count_risk(RiskLevel.medium)
    low_cases = await count_risk(RiskLevel.low)

    # AI-generated detections (ai_generated_probability > 0.6)
    ai_generated_detected = (await db.execute(
        select(func.count(AnalysisResult.id))
        .join(Claim, AnalysisResult.claim_id == Claim.id)
        .where(Claim.user_id == user_uuid, AnalysisResult.ai_generated_probability > 0.6)
    )).scalar() or 0

    # Duplicate detections
    duplicates_detected = (await db.execute(
        select(func.count(AnalysisResult.id))
        .join(Claim, AnalysisResult.claim_id == Claim.id)
        .where(Claim.user_id == user_uuid, AnalysisResult.duplicate_probability > 0.7)
    )).scalar() or 0

    # Average trust score
    avg_trust = (await db.execute(
        select(func.avg(AnalysisResult.trust_score))
        .join(Claim, AnalysisResult.claim_id == Claim.id)
        .where(Claim.user_id == user_uuid)
    )).scalar() or 0.0

    # Average processing time
    avg_processing = (await db.execute(
        select(func.avg(AnalysisResult.processing_time_ms))
        .join(Claim, AnalysisResult.claim_id == Claim.id)
        .where(Claim.user_id == user_uuid)
    )).scalar() or 0.0

    # Breakdown by claim type
    async def count_type(t: ClaimType) -> int:
        return (await db.execute(
            select(func.count(Claim.id)).where(Claim.user_id == user_uuid, Claim.claim_type == t)
        )).scalar() or 0

    refund_claims = await count_type(ClaimType.refund_claim)
    merchant_uploads = await count_type(ClaimType.merchant_upload)
    delivery_proofs = await count_type(ClaimType.delivery_proof)

    fraud_rate = fraud_detected / total_analyzed if total_analyzed > 0 else 0.0

    return DashboardStats(
        total_claims=total_claims,
        total_analyzed=total_analyzed,
        fraud_detected=fraud_detected,
        fraud_rate=round(fraud_rate, 4),
        ai_generated_detected=ai_generated_detected,
        duplicates_detected=duplicates_detected,
        critical_cases=critical_cases,
        high_cases=high_cases,
        medium_cases=medium_cases,
        low_cases=low_cases,
        avg_trust_score=round(float(avg_trust), 2),
        avg_processing_time_ms=round(float(avg_processing), 2),
        refund_claims=refund_claims,
        merchant_uploads=merchant_uploads,
        delivery_proofs=delivery_proofs,
    )


@router.get("/trends", response_model=DashboardTrendsResponse)
async def get_trends(
    days: int = Query(default=30, ge=7, le=365),
    current_user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """
    Get daily trend data for charts.
    Returns aggregated stats per day for the specified period.
    """
    user_uuid = uuid.UUID(current_user_id)
    start_date = datetime.now(timezone.utc) - timedelta(days=days)

    dialect_name = db.bind.dialect.name
    from sqlalchemy import case

    if dialect_name == "sqlite":
        day_expr = func.date(Claim.created_at).label("day")
        group_expr = func.date(Claim.created_at)
        fraud_sum_expr = func.sum(case((AnalysisResult.is_flagged == True, 1), else_=0)).label("fraud_count")
    else:
        day_expr = func.date_trunc('day', Claim.created_at).label("day")
        group_expr = func.date_trunc('day', Claim.created_at)
        fraud_sum_expr = func.sum(
            func.cast(AnalysisResult.is_flagged, db.bind.dialect.type_descriptor(type(True)))
        ).label("fraud_count")

    rows = (await db.execute(
        select(
            day_expr,
            func.count(Claim.id).label("total_claims"),
            func.count(AnalysisResult.id).label("analyzed"),
            fraud_sum_expr,
            func.avg(AnalysisResult.trust_score).label("avg_trust"),
        )
        .outerjoin(AnalysisResult, AnalysisResult.claim_id == Claim.id)
        .where(
            Claim.user_id == user_uuid,
            Claim.created_at >= start_date,
        )
        .group_by(group_expr)
        .order_by(group_expr)
    )).all()

    data_points = []
    for row in rows:
        day_val = row.day
        if isinstance(day_val, str):
            date_str = day_val
        elif hasattr(day_val, "strftime"):
            date_str = day_val.strftime("%Y-%m-%d")
        else:
            date_str = str(day_val) if day_val else ""

        data_points.append(TrendDataPoint(
            date=date_str,
            total_claims=row.total_claims or 0,
            fraud_detected=int(row.fraud_count or 0),
            ai_generated=0,
            duplicates=0,
            avg_trust_score=round(float(row.avg_trust or 0), 2),
        ))

    return DashboardTrendsResponse(period=f"{days}d", data_points=data_points)


@router.get("/notifications")
async def get_notifications(
    unread_only: bool = Query(default=False),
    current_user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Get user notifications."""
    from app.models.audit import Notification

    query = select(Notification).where(Notification.user_id == uuid.UUID(current_user_id))
    if unread_only:
        query = query.where(Notification.is_read == "false")

    query = query.order_by(Notification.created_at.desc()).limit(50)
    result = await db.execute(query)
    notifications = result.scalars().all()

    return {
        "total": len(notifications),
        "unread": sum(1 for n in notifications if n.is_read == "false"),
        "notifications": [
            {
                "id": str(n.id),
                "title": n.title,
                "message": n.message,
                "type": n.notification_type,
                "is_read": n.is_read == "true",
                "claim_id": str(n.claim_id) if n.claim_id else None,
                "created_at": n.created_at.isoformat(),
            }
            for n in notifications
        ],
    }
