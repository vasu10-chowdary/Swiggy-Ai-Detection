"""
FakeProof AI — Pydantic Schemas
Request/response validation models for all API endpoints.
"""

from pydantic import BaseModel, EmailStr, Field, field_validator
from typing import Optional, List, Any, Dict
from datetime import datetime
from uuid import UUID
from enum import Enum


# ═══════════════════════════════════════════════════════════════════════════════
# AUTH SCHEMAS
# ═══════════════════════════════════════════════════════════════════════════════

class UserRegisterRequest(BaseModel):
    email: EmailStr
    full_name: str = Field(..., min_length=2, max_length=255)
    password: str = Field(..., min_length=8, max_length=100)
    department: Optional[str] = None

    @field_validator("password")
    @classmethod
    def password_strength(cls, v):
        if not any(c.isupper() for c in v):
            raise ValueError("Password must contain at least one uppercase letter")
        if not any(c.isdigit() for c in v):
            raise ValueError("Password must contain at least one digit")
        return v


class UserLoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int  # seconds


class RefreshTokenRequest(BaseModel):
    refresh_token: str


class UserResponse(BaseModel):
    id: UUID
    email: str
    full_name: str
    role: str
    is_active: bool
    department: Optional[str]
    created_at: datetime
    last_login: Optional[datetime]

    model_config = {"from_attributes": True}


# ═══════════════════════════════════════════════════════════════════════════════
# CLAIM SCHEMAS
# ═══════════════════════════════════════════════════════════════════════════════

class ClaimCreateRequest(BaseModel):
    claim_type: str = Field(..., pattern="^(refund_claim|merchant_upload|delivery_proof)$")
    title: str = Field(..., min_length=5, max_length=500)
    description: Optional[str] = Field(None, max_length=2000)
    order_id: Optional[str] = Field(None, max_length=100)


class ClaimResponse(BaseModel):
    id: UUID
    claim_type: str
    status: str
    title: str
    description: Optional[str]
    order_id: Optional[str]
    original_filename: str
    file_size_bytes: Optional[int]
    image_width: Optional[int]
    image_height: Optional[int]
    image_hash: Optional[str]
    created_at: datetime
    updated_at: Optional[datetime]

    model_config = {"from_attributes": True}


class ClaimListResponse(BaseModel):
    total: int
    page: int
    page_size: int
    items: List[ClaimResponse]


class ClaimUpdateRequest(BaseModel):
    status: Optional[str] = None
    review_notes: Optional[str] = None


# ═══════════════════════════════════════════════════════════════════════════════
# ANALYSIS SCHEMAS
# ═══════════════════════════════════════════════════════════════════════════════

class DetectorResult(BaseModel):
    score: float = Field(..., ge=0.0, le=1.0, description="Fraud likelihood from this detector (0=clean, 1=fraud)")
    confidence: float = Field(..., ge=0.0, le=1.0)
    findings: List[str] = []
    raw_data: Optional[Dict[str, Any]] = None


class AnomalyRegion(BaseModel):
    x: int
    y: int
    width: int
    height: int
    label: str
    confidence: float
    severity: str  # low | medium | high


class AnalysisResultResponse(BaseModel):
    id: UUID
    claim_id: UUID

    # Core scores
    trust_score: float
    fraud_probability: float
    ai_generated_probability: float
    duplicate_probability: float
    manipulation_probability: float
    confidence: float
    risk_level: str
    is_flagged: bool

    # Per-detector breakdown
    detector_scores: Dict[str, DetectorResult]

    # Detailed findings
    metadata_findings: Optional[Dict[str, Any]]
    compression_findings: Optional[Dict[str, Any]]
    ai_detector_findings: Optional[Dict[str, Any]]
    duplicate_findings: Optional[Dict[str, Any]]
    ocr_findings: Optional[Dict[str, Any]]
    spatial_findings: Optional[Dict[str, Any]]

    # Explainability
    explanation_text: Optional[str]
    heatmap_url: Optional[str]
    anomaly_regions: Optional[List[AnomalyRegion]]

    # Duplicate info
    duplicate_of_claim_id: Optional[UUID]
    similarity_score: Optional[float]

    # OCR
    extracted_text: Optional[str]
    ocr_confidence: Optional[float]

    # Processing
    processing_time_ms: Optional[float]
    model_version: Optional[str]
    created_at: datetime

    model_config = {"from_attributes": True}


class AnalysisWithClaimResponse(BaseModel):
    claim: ClaimResponse
    analysis: AnalysisResultResponse


# ═══════════════════════════════════════════════════════════════════════════════
# DASHBOARD SCHEMAS
# ═══════════════════════════════════════════════════════════════════════════════

class DashboardStats(BaseModel):
    total_claims: int
    total_analyzed: int
    fraud_detected: int
    fraud_rate: float
    ai_generated_detected: int
    duplicates_detected: int
    critical_cases: int
    high_cases: int
    medium_cases: int
    low_cases: int
    avg_trust_score: float
    avg_processing_time_ms: float

    # Breakdown by claim type
    refund_claims: int
    merchant_uploads: int
    delivery_proofs: int


class TrendDataPoint(BaseModel):
    date: str
    total_claims: int
    fraud_detected: int
    ai_generated: int
    duplicates: int
    avg_trust_score: float


class DashboardTrendsResponse(BaseModel):
    period: str
    data_points: List[TrendDataPoint]


# ═══════════════════════════════════════════════════════════════════════════════
# ADMIN SCHEMAS
# ═══════════════════════════════════════════════════════════════════════════════

class AdminFlagUpdateRequest(BaseModel):
    action: str = Field(..., pattern="^(approve|reject|escalate|under_review)$")
    notes: Optional[str] = Field(None, max_length=2000)


class AuditLogResponse(BaseModel):
    id: UUID
    user_id: Optional[UUID]
    action: str
    resource_type: Optional[str]
    resource_id: Optional[str]
    details: Optional[Dict[str, Any]]
    ip_address: Optional[str]
    success: str
    created_at: datetime

    model_config = {"from_attributes": True}


# ═══════════════════════════════════════════════════════════════════════════════
# NOTIFICATION SCHEMAS
# ═══════════════════════════════════════════════════════════════════════════════

class NotificationResponse(BaseModel):
    id: UUID
    title: str
    message: str
    notification_type: str
    is_read: str
    claim_id: Optional[UUID]
    action_url: Optional[str]
    created_at: datetime

    model_config = {"from_attributes": True}


# ═══════════════════════════════════════════════════════════════════════════════
# COMMON SCHEMAS
# ═══════════════════════════════════════════════════════════════════════════════

class APIResponse(BaseModel):
    success: bool = True
    message: str = "OK"
    data: Optional[Any] = None


class ErrorResponse(BaseModel):
    success: bool = False
    message: str
    error_code: Optional[str] = None
    details: Optional[Any] = None


class PaginationParams(BaseModel):
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=100)
    sort_by: Optional[str] = "created_at"
    sort_order: Optional[str] = "desc"
