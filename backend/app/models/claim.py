"""
FakeProof AI — Claim ORM Model
Represents an image submission (refund claim, merchant upload, delivery proof).
"""

from sqlalchemy import Column, String, DateTime, Enum as SAEnum, ForeignKey, Integer, Text, BigInteger
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import uuid
import enum
from app.core.database import Base


class ClaimType(str, enum.Enum):
    refund_claim = "refund_claim"
    merchant_upload = "merchant_upload"
    delivery_proof = "delivery_proof"


class ClaimStatus(str, enum.Enum):
    pending = "pending"
    analyzing = "analyzing"
    analyzed = "analyzed"
    approved = "approved"       # Claim is legitimate
    rejected = "rejected"       # Claim flagged as fraud
    under_review = "under_review"
    escalated = "escalated"


class Claim(Base):
    __tablename__ = "claims"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)

    # Claim details
    claim_type = Column(SAEnum(ClaimType), nullable=False, index=True)
    status = Column(SAEnum(ClaimStatus), default=ClaimStatus.pending, nullable=False, index=True)
    title = Column(String(500), nullable=False)
    description = Column(Text, nullable=True)
    order_id = Column(String(100), nullable=True, index=True)  # Swiggy order reference

    # File storage
    original_filename = Column(String(500), nullable=False)
    stored_filename = Column(String(500), nullable=False)
    file_path = Column(String(1000), nullable=False)
    file_size_bytes = Column(BigInteger, nullable=True)
    mime_type = Column(String(100), nullable=True)
    image_hash = Column(String(64), nullable=True, index=True)  # SHA-256 hash

    # Metadata extracted from image
    image_width = Column(Integer, nullable=True)
    image_height = Column(Integer, nullable=True)
    has_exif = Column(String(10), nullable=True)  # "yes" | "no" | "stripped"

    # Admin override
    reviewed_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    review_notes = Column(Text, nullable=True)
    reviewed_at = Column(DateTime(timezone=True), nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False, index=True)
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    user = relationship("User", back_populates="claims", foreign_keys=[user_id])
    reviewer = relationship("User", foreign_keys=[reviewed_by])
    analysis_result = relationship("AnalysisResult", back_populates="claim", uselist=False, cascade="all, delete-orphan", foreign_keys="[AnalysisResult.claim_id]")
    embedding = relationship("ImageEmbedding", back_populates="claim", uselist=False, cascade="all, delete-orphan")
    audit_logs = relationship("AuditLog", back_populates="claim")

    def __repr__(self):
        return f"<Claim {self.id} [{self.claim_type}] {self.status}>"
