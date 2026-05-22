"""FakeProof AI — Model package init"""
from app.models.user import User, UserRole
from app.models.claim import Claim, ClaimType, ClaimStatus
from app.models.analysis import AnalysisResult, RiskLevel
from app.models.embedding import ImageEmbedding
from app.models.audit import AuditLog, Notification

__all__ = [
    "User", "UserRole",
    "Claim", "ClaimType", "ClaimStatus",
    "AnalysisResult", "RiskLevel",
    "ImageEmbedding",
    "AuditLog", "Notification",
]
