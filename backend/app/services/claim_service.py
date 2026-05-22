"""
FakeProof AI — Claim Processing Service
Background service that runs the ML pipeline on uploaded images
and saves analysis results to the database.
"""

import logging
import uuid
import os
from datetime import datetime, timezone

from app.core.database import AsyncSessionLocal
from app.models.claim import Claim, ClaimStatus
from app.models.analysis import AnalysisResult, RiskLevel
from app.models.embedding import ImageEmbedding
from app.models.audit import AuditLog, Notification
from app.ml.pipeline import get_pipeline
from app.services import faiss_service
from app.core.config import settings
import numpy as np

logger = logging.getLogger(__name__)


async def process_claim_analysis(claim_id: str, file_path: str, claim_type: str):
    """
    Background task: run fraud detection pipeline and save results.

    Args:
        claim_id: UUID string of the claim
        file_path: Absolute path to the uploaded image
        claim_type: Type of claim for context-aware analysis
    """
    logger.info(f"Starting background analysis for claim {claim_id}")

    async with AsyncSessionLocal() as db:
        try:
            # Run ML pipeline
            pipeline = get_pipeline()
            result = pipeline.analyze(
                image_path=file_path,
                claim_id=claim_id,
                claim_type=claim_type,
                check_duplicates=True,
            )

            # ── Save analysis result ───────────────────────────────────────────
            # Build detector_scores as JSON-serializable dict
            detector_scores_json = {}
            for k, v in result.get("detector_scores", {}).items():
                detector_scores_json[k] = {
                    "score": float(v.get("score", 0)),
                    "confidence": float(v.get("confidence", 0)),
                    "findings": v.get("findings", []),
                }

            analysis = AnalysisResult(
                claim_id=uuid.UUID(claim_id),
                trust_score=float(result["trust_score"]),
                fraud_probability=float(result["fraud_probability"]),
                ai_generated_probability=float(result["ai_generated_probability"]),
                duplicate_probability=float(result["duplicate_probability"]),
                manipulation_probability=float(result["manipulation_probability"]),
                confidence=float(result["confidence"]),
                risk_level=RiskLevel(result["risk_level"]),
                is_flagged=bool(result["is_flagged"]),
                detector_scores=detector_scores_json,
                metadata_findings=result.get("metadata_findings"),
                compression_findings=result.get("compression_findings"),
                ai_detector_findings=result.get("ai_detector_findings"),
                duplicate_findings=result.get("duplicate_findings"),
                ocr_findings=result.get("ocr_findings"),
                spatial_findings=result.get("spatial_findings"),
                explanation_text=result.get("explanation_text"),
                heatmap_path=result.get("heatmap_path"),
                anomaly_regions=result.get("anomaly_regions"),
                duplicate_of_claim_id=uuid.UUID(result["duplicate_of_claim_id"]) if result.get("duplicate_of_claim_id") else None,
                similarity_score=result.get("similarity_score"),
                extracted_text=result.get("extracted_text"),
                ocr_confidence=result.get("ocr_confidence"),
                processing_time_ms=result.get("processing_time_ms"),
                model_version=result.get("model_version"),
            )
            db.add(analysis)

            # ── Save embedding ─────────────────────────────────────────────────
            embedding = result.get("embedding")
            if embedding is not None and isinstance(embedding, np.ndarray):
                embedding_bytes = embedding.astype(np.float32).tobytes()
                phash = None
                try:
                    from PIL import Image
                    img = Image.open(file_path)
                    from app.ml.duplicate_detector import DuplicateDetector
                    dd = DuplicateDetector.__new__(DuplicateDetector)
                    hashes = dd.compute_hashes(img)
                    phash = hashes.get("phash")
                except Exception:
                    pass

                # Compute SHA-256
                import hashlib
                sha256 = hashlib.sha256()
                with open(file_path, "rb") as f:
                    for chunk in iter(lambda: f.read(65536), b""):
                        sha256.update(chunk)
                image_hash = sha256.hexdigest()

                img_embedding = ImageEmbedding(
                    claim_id=uuid.UUID(claim_id),
                    image_hash=image_hash,
                    embedding_bytes=embedding_bytes,
                    embedding_dim="512",
                    phash=phash,
                )
                db.add(img_embedding)

                # Add to FAISS index
                index_id = faiss_service.add_embedding(claim_id, embedding)
                if index_id >= 0:
                    img_embedding.faiss_index_id = str(index_id)

            # ── Update claim status ────────────────────────────────────────────
            from sqlalchemy import update as sql_update
            new_status = ClaimStatus.analyzed
            await db.execute(
                sql_update(Claim)
                .where(Claim.id == uuid.UUID(claim_id))
                .values(status=new_status)
            )

            # ── Create notification for high-risk detections ────────────────────
            if result["risk_level"] in ["high", "critical"] and settings.NOTIFY_ON_HIGH_RISK:
                # Get claim user_id
                from sqlalchemy import select
                claim_result = await db.execute(select(Claim).where(Claim.id == uuid.UUID(claim_id)))
                claim_obj = claim_result.scalar_one_or_none()
                if claim_obj:
                    notification = Notification(
                        user_id=claim_obj.user_id,
                        title=f"🚨 {result['risk_level'].upper()} Risk Detected",
                        message=(
                            f"Fraud analysis complete for '{claim_obj.title}'. "
                            f"Trust Score: {result['trust_score']:.0f}/100. "
                            f"Fraud Probability: {result['fraud_probability']*100:.1f}%."
                        ),
                        notification_type="critical" if result["risk_level"] == "critical" else "warning",
                        claim_id=uuid.UUID(claim_id),
                        action_url=f"/analysis/{claim_id}",
                    )
                    db.add(notification)

            # Audit log
            audit = AuditLog(
                action="ANALYSIS_COMPLETED",
                resource_type="claim",
                resource_id=claim_id,
                claim_id=uuid.UUID(claim_id),
                details={
                    "trust_score": result["trust_score"],
                    "risk_level": result["risk_level"],
                    "is_flagged": result["is_flagged"],
                    "processing_time_ms": result.get("processing_time_ms"),
                },
            )
            db.add(audit)
            await db.commit()

            logger.info(
                f"Analysis saved for claim {claim_id}: "
                f"trust={result['trust_score']:.1f} "
                f"risk={result['risk_level']} "
                f"flagged={result['is_flagged']}"
            )

        except Exception as e:
            logger.error(f"Failed to process analysis for claim {claim_id}: {e}", exc_info=True)
            # Mark claim as needing manual review
            try:
                await db.execute(
                    sql_update(Claim)
                    .where(Claim.id == uuid.UUID(claim_id))
                    .values(status=ClaimStatus.under_review)
                )
                await db.commit()
            except Exception:
                pass
