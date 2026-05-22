"""
FakeProof AI — Analysis API Routes
Retrieve fraud analysis results, history, and heatmaps.
"""

import uuid
import os
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.core.security import get_current_user_id
from app.core.config import settings
from app.models.claim import Claim
from app.models.analysis import AnalysisResult
from app.schemas.schemas import AnalysisResultResponse, AnalysisWithClaimResponse, ClaimResponse

router = APIRouter(prefix="/analysis", tags=["Analysis"])


@router.get("/{claim_id}", response_model=AnalysisWithClaimResponse)
async def get_analysis(
    claim_id: str,
    current_user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Get fraud analysis results for a specific claim."""
    try:
        claim_uuid = uuid.UUID(claim_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid claim ID")

    # Fetch claim (verify ownership)
    claim_result = await db.execute(
        select(Claim).where(
            Claim.id == claim_uuid,
            Claim.user_id == uuid.UUID(current_user_id)
        )
    )
    claim = claim_result.scalar_one_or_none()
    if not claim:
        raise HTTPException(status_code=404, detail="Claim not found")

    # Fetch analysis
    analysis_result = await db.execute(
        select(AnalysisResult).where(AnalysisResult.claim_id == claim_uuid)
    )
    analysis = analysis_result.scalar_one_or_none()

    if not analysis:
        raise HTTPException(
            status_code=404,
            detail="Analysis not yet complete. Please wait a moment and try again."
        )

    # Build heatmap URL if heatmap exists
    heatmap_url = None
    if analysis.heatmap_path and os.path.exists(analysis.heatmap_path):
        heatmap_filename = os.path.basename(analysis.heatmap_path)
        heatmap_url = f"/api/v1/analysis/heatmap/{heatmap_filename}"

    # Build detector_scores as proper DetectorResult objects
    detector_scores = {}
    for k, v in (analysis.detector_scores or {}).items():
        detector_scores[k] = {
            "score": v.get("score", 0.0),
            "confidence": v.get("confidence", 0.0),
            "findings": v.get("findings", []),
            "raw_data": None,
        }

    analysis_response = AnalysisResultResponse(
        id=analysis.id,
        claim_id=analysis.claim_id,
        trust_score=analysis.trust_score,
        fraud_probability=analysis.fraud_probability,
        ai_generated_probability=analysis.ai_generated_probability,
        duplicate_probability=analysis.duplicate_probability,
        manipulation_probability=analysis.manipulation_probability,
        confidence=analysis.confidence,
        risk_level=analysis.risk_level.value,
        is_flagged=analysis.is_flagged,
        detector_scores=detector_scores,
        metadata_findings=analysis.metadata_findings,
        compression_findings=analysis.compression_findings,
        ai_detector_findings=analysis.ai_detector_findings,
        duplicate_findings=analysis.duplicate_findings,
        ocr_findings=analysis.ocr_findings,
        spatial_findings=analysis.spatial_findings,
        explanation_text=analysis.explanation_text,
        heatmap_url=heatmap_url,
        anomaly_regions=analysis.anomaly_regions,
        duplicate_of_claim_id=analysis.duplicate_of_claim_id,
        similarity_score=analysis.similarity_score,
        extracted_text=analysis.extracted_text,
        ocr_confidence=analysis.ocr_confidence,
        processing_time_ms=analysis.processing_time_ms,
        model_version=analysis.model_version,
        created_at=analysis.created_at,
    )

    return AnalysisWithClaimResponse(
        claim=ClaimResponse.model_validate(claim),
        analysis=analysis_response,
    )


@router.get("/heatmap/{filename}")
async def get_heatmap(filename: str, current_user_id: str = Depends(get_current_user_id)):
    """Serve heatmap image files."""
    # Sanitize filename to prevent path traversal
    safe_filename = os.path.basename(filename)
    heatmap_path = os.path.join(settings.HEATMAP_DIR, safe_filename)

    if not os.path.exists(heatmap_path):
        raise HTTPException(status_code=404, detail="Heatmap not found")

    return FileResponse(heatmap_path, media_type="image/png")


@router.get("/history/all")
async def get_analysis_history(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    risk_level: Optional[str] = Query(default=None),
    is_flagged: Optional[bool] = Query(default=None),
    current_user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Get analysis history for the current user."""
    # Join analysis with claims to filter by user
    query = (
        select(AnalysisResult, Claim)
        .join(Claim, AnalysisResult.claim_id == Claim.id)
        .where(Claim.user_id == uuid.UUID(current_user_id))
    )

    if risk_level:
        from app.models.analysis import RiskLevel
        try:
            query = query.where(AnalysisResult.risk_level == RiskLevel(risk_level))
        except ValueError:
            pass

    if is_flagged is not None:
        query = query.where(AnalysisResult.is_flagged == is_flagged)

    # Count total
    count_q = select(func.count()).select_from(
        select(AnalysisResult).join(Claim, AnalysisResult.claim_id == Claim.id)
        .where(Claim.user_id == uuid.UUID(current_user_id)).subquery()
    )
    total = (await db.execute(count_q)).scalar() or 0

    query = query.order_by(AnalysisResult.created_at.desc())
    query = query.offset((page - 1) * page_size).limit(page_size)
    rows = (await db.execute(query)).all()

    items = []
    for analysis, claim in rows:
        items.append({
            "claim_id": str(claim.id),
            "claim_type": claim.claim_type.value,
            "claim_title": claim.title,
            "trust_score": analysis.trust_score,
            "fraud_probability": analysis.fraud_probability,
            "risk_level": analysis.risk_level.value,
            "is_flagged": analysis.is_flagged,
            "created_at": analysis.created_at.isoformat(),
        })

    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "items": items,
    }
