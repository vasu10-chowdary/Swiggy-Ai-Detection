"""
FakeProof AI — Admin API Routes
Admin-only endpoints for case review, audit logs, and system management.
"""

import uuid
from typing import Optional
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, update

from app.core.database import get_db
from app.core.security import get_current_user_id, require_role
from app.models.claim import Claim, ClaimStatus
from app.models.analysis import AnalysisResult, RiskLevel
from app.models.audit import AuditLog
from app.models.user import User
from app.schemas.schemas import AdminFlagUpdateRequest, AuditLogResponse, APIResponse

router = APIRouter(prefix="/admin", tags=["Admin"])

# All admin routes require analyst or admin role
ANALYST_ROLES = ["analyst", "admin", "superadmin"]
ADMIN_ROLES = ["admin", "superadmin"]


@router.get("/flagged")
async def get_flagged_cases(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    risk_level: Optional[str] = Query(default=None),
    claim_type: Optional[str] = Query(default=None),
    status_filter: Optional[str] = Query(default=None, alias="status"),
    _auth=Depends(require_role(ANALYST_ROLES)),
    db: AsyncSession = Depends(get_db),
):
    """Get all flagged fraud cases for review. Admin/Analyst only."""
    query = (
        select(AnalysisResult, Claim, User)
        .join(Claim, AnalysisResult.claim_id == Claim.id)
        .join(User, Claim.user_id == User.id)
        .where(AnalysisResult.is_flagged == True)
    )

    if risk_level:
        try:
            query = query.where(AnalysisResult.risk_level == RiskLevel(risk_level))
        except ValueError:
            pass

    if claim_type:
        from app.models.claim import ClaimType
        try:
            query = query.where(Claim.claim_type == ClaimType(claim_type))
        except ValueError:
            pass

    if status_filter:
        try:
            query = query.where(Claim.status == ClaimStatus(status_filter))
        except ValueError:
            pass

    # Count
    count = (await db.execute(
        select(func.count(AnalysisResult.id))
        .join(Claim, AnalysisResult.claim_id == Claim.id)
        .where(AnalysisResult.is_flagged == True)
    )).scalar() or 0

    query = query.order_by(AnalysisResult.created_at.desc())
    query = query.offset((page - 1) * page_size).limit(page_size)
    rows = (await db.execute(query)).all()

    items = []
    for analysis, claim, user in rows:
        items.append({
            "claim_id": str(claim.id),
            "claim_type": claim.claim_type.value,
            "claim_title": claim.title,
            "claim_status": claim.status.value,
            "user_email": user.email,
            "user_name": user.full_name,
            "trust_score": analysis.trust_score,
            "fraud_probability": analysis.fraud_probability,
            "risk_level": analysis.risk_level.value,
            "ai_generated_probability": analysis.ai_generated_probability,
            "duplicate_probability": analysis.duplicate_probability,
            "explanation_text": analysis.explanation_text,
            "is_flagged": analysis.is_flagged,
            "created_at": claim.created_at.isoformat(),
            "analyzed_at": analysis.created_at.isoformat(),
        })

    return {
        "total": count,
        "page": page,
        "page_size": page_size,
        "items": items,
    }


@router.patch("/flagged/{claim_id}", response_model=APIResponse)
async def update_flag_status(
    claim_id: str,
    data: AdminFlagUpdateRequest,
    request: Request,
    _auth=Depends(require_role(ANALYST_ROLES)),
    db: AsyncSession = Depends(get_db),
):
    """Approve or reject a flagged case. Updates claim status with admin notes."""
    try:
        claim_uuid = uuid.UUID(claim_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid claim ID")

    result = await db.execute(select(Claim).where(Claim.id == claim_uuid))
    claim = result.scalar_one_or_none()
    if not claim:
        raise HTTPException(status_code=404, detail="Claim not found")

    # Map action to status
    status_map = {
        "approve": ClaimStatus.approved,
        "reject": ClaimStatus.rejected,
        "escalate": ClaimStatus.escalated,
        "under_review": ClaimStatus.under_review,
    }
    new_status = status_map[data.action]

    reviewer_id = _auth.get("sub")

    await db.execute(
        update(Claim)
        .where(Claim.id == claim_uuid)
        .values(
            status=new_status,
            review_notes=data.notes,
            reviewed_by=uuid.UUID(reviewer_id) if reviewer_id else None,
            reviewed_at=datetime.now(timezone.utc),
        )
    )

    # Audit log
    audit = AuditLog(
        user_id=uuid.UUID(reviewer_id) if reviewer_id else None,
        action=f"ADMIN_{data.action.upper()}",
        resource_type="claim",
        resource_id=claim_id,
        claim_id=claim_uuid,
        details={"action": data.action, "notes": data.notes},
        ip_address=request.client.host if request.client else None,
    )
    db.add(audit)
    await db.commit()

    return APIResponse(
        success=True,
        message=f"Claim {data.action}d successfully",
        data={"claim_id": claim_id, "new_status": new_status.value}
    )


@router.get("/audit-logs")
async def get_audit_logs(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    action_filter: Optional[str] = Query(default=None),
    _auth=Depends(require_role(ADMIN_ROLES)),
    db: AsyncSession = Depends(get_db),
):
    """Get system audit logs. Admin only."""
    query = select(AuditLog).order_by(AuditLog.created_at.desc())

    if action_filter:
        query = query.where(AuditLog.action.ilike(f"%{action_filter}%"))

    count = (await db.execute(select(func.count(AuditLog.id)))).scalar() or 0

    query = query.offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(query)
    logs = result.scalars().all()

    return {
        "total": count,
        "page": page,
        "page_size": page_size,
        "items": [
            {
                "id": str(log.id),
                "user_id": str(log.user_id) if log.user_id else None,
                "action": log.action,
                "resource_type": log.resource_type,
                "resource_id": log.resource_id,
                "details": log.details,
                "ip_address": log.ip_address,
                "success": log.success,
                "created_at": log.created_at.isoformat(),
            }
            for log in logs
        ],
    }


@router.get("/stats/system")
async def get_system_stats(
    _auth=Depends(require_role(ADMIN_ROLES)),
    db: AsyncSession = Depends(get_db),
):
    """Get system-wide statistics for admin dashboard."""
    total_users = (await db.execute(select(func.count(User.id)))).scalar() or 0
    total_claims = (await db.execute(select(func.count(Claim.id)))).scalar() or 0
    total_analyses = (await db.execute(select(func.count(AnalysisResult.id)))).scalar() or 0
    total_flagged = (await db.execute(
        select(func.count(AnalysisResult.id)).where(AnalysisResult.is_flagged == True)
    )).scalar() or 0

    from app.services.faiss_service import get_index_stats
    faiss_stats = get_index_stats()

    return {
        "total_users": total_users,
        "total_claims": total_claims,
        "total_analyses": total_analyses,
        "total_flagged": total_flagged,
        "fraud_rate": round(total_flagged / total_analyses, 4) if total_analyses > 0 else 0.0,
        "faiss_index": faiss_stats,
    }
