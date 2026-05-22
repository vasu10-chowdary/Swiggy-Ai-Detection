"""
FakeProof AI — Report API Route
Generate and download PDF fraud analysis reports.
"""

import uuid
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.database import get_db
from app.core.security import get_current_user_id
from app.models.claim import Claim
from app.models.analysis import AnalysisResult
from app.models.user import User

router = APIRouter(prefix="/reports", tags=["Reports"])


@router.get("/{claim_id}/pdf")
async def download_pdf_report(
    claim_id: str,
    current_user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Generate and download a PDF fraud analysis report for a claim."""
    try:
        claim_uuid = uuid.UUID(claim_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid claim ID")

    # Verify ownership
    claim_result = await db.execute(
        select(Claim).where(Claim.id == claim_uuid, Claim.user_id == uuid.UUID(current_user_id))
    )
    claim = claim_result.scalar_one_or_none()
    if not claim:
        raise HTTPException(status_code=404, detail="Claim not found")

    analysis_result = await db.execute(
        select(AnalysisResult).where(AnalysisResult.claim_id == claim_uuid)
    )
    analysis = analysis_result.scalar_one_or_none()
    if not analysis:
        raise HTTPException(status_code=404, detail="Analysis not complete")

    # Get user name
    user_result = await db.execute(select(User).where(User.id == uuid.UUID(current_user_id)))
    user = user_result.scalar_one_or_none()
    user_name = user.full_name if user else "FakeProof AI User"

    # Generate PDF
    try:
        from app.services.report_service import generate_fraud_report

        claim_dict = {
            "id": str(claim.id),
            "claim_type": claim.claim_type.value,
            "title": claim.title,
            "original_filename": claim.original_filename,
            "file_size_bytes": claim.file_size_bytes,
            "created_at": claim.created_at.isoformat() if claim.created_at else None,
        }
        analysis_dict = {
            "trust_score": analysis.trust_score,
            "fraud_probability": analysis.fraud_probability,
            "ai_generated_probability": analysis.ai_generated_probability,
            "duplicate_probability": analysis.duplicate_probability,
            "manipulation_probability": analysis.manipulation_probability,
            "confidence": analysis.confidence,
            "risk_level": analysis.risk_level.value,
            "is_flagged": analysis.is_flagged,
            "detector_scores": analysis.detector_scores or {},
            "explanation_text": analysis.explanation_text,
            "processing_time_ms": analysis.processing_time_ms,
            "model_version": analysis.model_version,
        }

        pdf_path = generate_fraud_report(claim_dict, analysis_dict, user_name)

        return FileResponse(
            pdf_path,
            media_type="application/pdf",
            filename=f"FakeProof_Report_{claim_id[:8]}.pdf",
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to generate report: {str(e)}")
