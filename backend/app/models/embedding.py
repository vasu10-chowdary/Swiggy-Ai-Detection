"""
FakeProof AI — Image Embedding ORM Model
Stores CLIP embeddings for duplicate detection via FAISS similarity search.
"""

from sqlalchemy import Column, String, DateTime, ForeignKey, LargeBinary, Float
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import uuid
from app.core.database import Base


class ImageEmbedding(Base):
    __tablename__ = "image_embeddings"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    claim_id = Column(UUID(as_uuid=True), ForeignKey("claims.id", ondelete="CASCADE"), unique=True, nullable=False, index=True)

    # SHA-256 hash for fast exact-match lookup before vector search
    image_hash = Column(String(64), nullable=False, index=True)

    # Serialized CLIP embedding vector (float32 array → binary)
    embedding_bytes = Column(LargeBinary, nullable=False)
    embedding_dim = Column(String(10), default="512", nullable=False)

    # FAISS index position (used to map search results back to claims)
    faiss_index_id = Column(String(50), nullable=True, index=True)

    # Perceptual hash for quick near-duplicate pre-filter
    phash = Column(String(64), nullable=True, index=True)
    dhash = Column(String(64), nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False, index=True)

    # Relationship
    claim = relationship("Claim", back_populates="embedding")

    def __repr__(self):
        return f"<ImageEmbedding claim={self.claim_id} dim={self.embedding_dim}>"
