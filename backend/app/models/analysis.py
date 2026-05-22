"""
FakeProof AI — Analysis Result ORM Model
Stores fraud detection scores and detailed detection evidence.
"""

from sqlalchemy import Column, String, Float, DateTime, ForeignKey, JSON, Enum as SAEnum, Text, Boolean
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import uuid
import enum
from app.core.database import Base


class RiskLevel(str, enum.Enum):
    low = "low"
    medium = "medium"
    high = "high"
    critical = "critical"


class AnalysisResult(Base):
    __tablename__ = "analysis_results"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    claim_id = Column(UUID(as_uuid=True), ForeignKey("claims.id", ondelete="CASCADE"), unique=True, nullable=False, index=True)

    # ── Core Fraud Scores ─────────────────────────────────────────────────────
    trust_score = Column(Float, nullable=False)                # 0–100; 100 = fully authentic
    fraud_probability = Column(Float, nullable=False)          # 0.0–1.0
    ai_generated_probability = Column(Float, nullable=False)   # 0.0–1.0
    duplicate_probability = Column(Float, nullable=False)      # 0.0–1.0
    manipulation_probability = Column(Float, nullable=False)   # 0.0–1.0
    confidence = Column(Float, nullable=False)                 # Overall pipeline confidence 0.0–1.0

    # ── Risk Classification ───────────────────────────────────────────────────
    risk_level = Column(SAEnum(RiskLevel), nullable=False, index=True)
    is_flagged = Column(Boolean, default=False, nullable=False, index=True)

    # ── Per-Detector Scores (JSON) ────────────────────────────────────────────
    # Structure: { "detector_name": { "score": float, "confidence": float, "findings": [...] } }
    detector_scores = Column(JSON, nullable=False, default=dict)

    # ── Metadata Analysis ─────────────────────────────────────────────────────
    metadata_findings = Column(JSON, nullable=True)
    compression_findings = Column(JSON, nullable=True)
    ai_detector_findings = Column(JSON, nullable=True)
    duplicate_findings = Column(JSON, nullable=True)
    ocr_findings = Column(JSON, nullable=True)
    spatial_findings = Column(JSON, nullable=True)

    # ── Explainable AI ────────────────────────────────────────────────────────
    explanation_text = Column(Text, nullable=True)             # Plain-language summary
    heatmap_path = Column(String(1000), nullable=True)         # Path to Grad-CAM heatmap image
    anomaly_regions = Column(JSON, nullable=True)              # [{x, y, w, h, label, confidence}]

    # ── Duplicate Detection ───────────────────────────────────────────────────
    duplicate_of_claim_id = Column(UUID(as_uuid=True), ForeignKey("claims.id"), nullable=True)
    similarity_score = Column(Float, nullable=True)            # Cosine similarity to nearest neighbor

    # ── OCR Results ───────────────────────────────────────────────────────────
    extracted_text = Column(Text, nullable=True)
    ocr_confidence = Column(Float, nullable=True)

    # ── Processing Metadata ───────────────────────────────────────────────────
    processing_time_ms = Column(Float, nullable=True)
    model_version = Column(String(50), nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False, index=True)
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    claim = relationship("Claim", back_populates="analysis_result", foreign_keys=[claim_id])
    duplicate_source = relationship("Claim", foreign_keys=[duplicate_of_claim_id])

    def __repr__(self):
        return f"<AnalysisResult claim={self.claim_id} trust={self.trust_score:.1f} risk={self.risk_level}>"
