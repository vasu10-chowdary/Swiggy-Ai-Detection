"""
FakeProof AI — Audit Log ORM Model
Immutable record of all system actions for compliance and forensic analysis.
"""

from sqlalchemy import Column, String, DateTime, ForeignKey, JSON, Text
from sqlalchemy.dialects.postgresql import UUID, INET
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import uuid
from app.core.database import Base


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)

    # Who performed the action
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)

    # What they did
    action = Column(String(100), nullable=False, index=True)   # e.g., "CLAIM_CREATED", "FRAUD_FLAGGED"
    resource_type = Column(String(50), nullable=True, index=True)  # e.g., "claim", "analysis", "user"
    resource_id = Column(String(100), nullable=True, index=True)   # UUID of affected resource

    # Context
    claim_id = Column(UUID(as_uuid=True), ForeignKey("claims.id", ondelete="SET NULL"), nullable=True, index=True)
    details = Column(JSON, nullable=True)                      # Action-specific payload
    notes = Column(Text, nullable=True)                        # Free-text admin notes

    # Request context
    ip_address = Column(String(50), nullable=True)
    user_agent = Column(String(500), nullable=True)
    endpoint = Column(String(200), nullable=True)
    http_method = Column(String(10), nullable=True)

    # Outcome
    success = Column(String(10), default="true", nullable=False)
    error_message = Column(Text, nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False, index=True)

    # Relationships
    user = relationship("User", back_populates="audit_logs")
    claim = relationship("Claim", back_populates="audit_logs")

    def __repr__(self):
        return f"<AuditLog {self.action} by user={self.user_id} at {self.created_at}>"


class Notification(Base):
    __tablename__ = "notifications"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)

    title = Column(String(255), nullable=False)
    message = Column(Text, nullable=False)
    notification_type = Column(String(50), default="info")   # info | warning | critical | success
    is_read = Column(String(10), default="false", nullable=False)
    claim_id = Column(UUID(as_uuid=True), nullable=True)
    action_url = Column(String(500), nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False, index=True)

    # Relationship
    user = relationship("User", back_populates="notifications")
