"""
FakeProof AI — Claims API Routes
Handles image upload, claim creation, and claim management.
"""

import os
import uuid
import hashlib
import aiofiles
from pathlib import Path
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form, Query, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, update
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.core.security import get_current_user_id, require_role
from app.core.config import settings
from app.models.claim import Claim, ClaimType, ClaimStatus
from app.models.audit import AuditLog
from app.schemas.schemas import ClaimResponse, ClaimListResponse, ClaimUpdateRequest, APIResponse
from app.services.claim_service import process_claim_analysis

router = APIRouter(prefix="/claims", tags=["Claims"])

ALLOWED_EXTENSIONS = {ext.lower() for ext in settings.ALLOWED_EXTENSIONS}
MAX_FILE_SIZE = settings.MAX_FILE_SIZE_MB * 1024 * 1024


@router.post("/upload", response_model=APIResponse, status_code=status.HTTP_201_CREATED)
async def upload_claim(
    background_tasks: BackgroundTasks,
    claim_type: str = Form(...),
    title: str = Form(...),
    description: Optional[str] = Form(None),
    order_id: Optional[str] = Form(None),
    file: UploadFile = File(...),
    current_user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """
    Upload an image for fraud analysis.
    Accepts JPG, PNG, WebP. Max 20MB.
    Analysis runs asynchronously in the background.
    """
    # ── File validation ────────────────────────────────────────────────────────
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file provided")

    extension = file.filename.rsplit(".", 1)[-1].lower() if "." in file.filename else ""
    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"File type '.{extension}' not allowed. Supported: {', '.join(ALLOWED_EXTENSIONS)}"
        )

    # Read file content for size validation
    content = await file.read()
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail=f"File too large ({len(content)/(1024*1024):.1f}MB). Maximum size: {settings.MAX_FILE_SIZE_MB}MB"
        )

    # Validate claim type
    try:
        claim_type_enum = ClaimType(claim_type)
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Invalid claim_type: {claim_type}")

    # ── Save file to disk ──────────────────────────────────────────────────────
    claim_id = str(uuid.uuid4())
    stored_filename = f"{claim_id}.{extension}"
    file_path = os.path.join(settings.UPLOAD_DIR, stored_filename)

    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    async with aiofiles.open(file_path, "wb") as f:
        await f.write(content)

    # Compute SHA-256 hash
    image_hash = hashlib.sha256(content).hexdigest()

    # ── Get image dimensions ───────────────────────────────────────────────────
    width, height = None, None
    try:
        from PIL import Image
        from io import BytesIO
        img = Image.open(BytesIO(content))
        width, height = img.size
    except Exception:
        pass

    # ── Create claim record ────────────────────────────────────────────────────
    claim = Claim(
        id=uuid.UUID(claim_id),
        user_id=uuid.UUID(current_user_id),
        claim_type=claim_type_enum,
        status=ClaimStatus.analyzing,
        title=title[:500],
        description=description,
        order_id=order_id,
        original_filename=file.filename[:500],
        stored_filename=stored_filename,
        file_path=file_path,
        file_size_bytes=len(content),
        mime_type=file.content_type,
        image_hash=image_hash,
        image_width=width,
        image_height=height,
    )
    db.add(claim)

    # Audit log
    audit = AuditLog(
        user_id=uuid.UUID(current_user_id),
        action="CLAIM_UPLOADED",
        resource_type="claim",
        resource_id=claim_id,
        claim_id=uuid.UUID(claim_id),
        details={"claim_type": claim_type, "filename": file.filename, "size_bytes": len(content)},
    )
    db.add(audit)
    await db.commit()

    # ── Trigger background analysis ────────────────────────────────────────────
    background_tasks.add_task(process_claim_analysis, claim_id, file_path, claim_type)

    return APIResponse(
        success=True,
        message="Image uploaded successfully. Analysis started.",
        data={
            "claim_id": claim_id,
            "status": "analyzing",
            "filename": file.filename,
            "size_bytes": len(content),
        }
    )


@router.get("", response_model=ClaimListResponse)
async def list_claims(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    claim_type: Optional[str] = Query(default=None),
    status_filter: Optional[str] = Query(default=None, alias="status"),
    current_user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """List the current user's claims with pagination and filtering."""
    query = select(Claim).where(Claim.user_id == uuid.UUID(current_user_id))

    if claim_type:
        try:
            query = query.where(Claim.claim_type == ClaimType(claim_type))
        except ValueError:
            pass

    if status_filter:
        try:
            query = query.where(Claim.status == ClaimStatus(status_filter))
        except ValueError:
            pass

    # Count total
    count_query = select(func.count()).select_from(
        query.subquery()
    )
    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0

    # Paginate
    query = query.order_by(Claim.created_at.desc())
    query = query.offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(query)
    claims = result.scalars().all()

    return ClaimListResponse(
        total=total,
        page=page,
        page_size=page_size,
        items=[ClaimResponse.model_validate(c) for c in claims],
    )


@router.get("/{claim_id}", response_model=ClaimResponse)
async def get_claim(
    claim_id: str,
    current_user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Get a specific claim by ID."""
    try:
        claim_uuid = uuid.UUID(claim_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid claim ID format")

    result = await db.execute(
        select(Claim).where(Claim.id == claim_uuid, Claim.user_id == uuid.UUID(current_user_id))
    )
    claim = result.scalar_one_or_none()

    if not claim:
        raise HTTPException(status_code=404, detail="Claim not found")

    return ClaimResponse.model_validate(claim)


@router.delete("/{claim_id}", response_model=APIResponse)
async def delete_claim(
    claim_id: str,
    current_user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Delete a claim and its associated files."""
    try:
        claim_uuid = uuid.UUID(claim_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid claim ID format")

    result = await db.execute(
        select(Claim).where(Claim.id == claim_uuid, Claim.user_id == uuid.UUID(current_user_id))
    )
    claim = result.scalar_one_or_none()

    if not claim:
        raise HTTPException(status_code=404, detail="Claim not found")

    # Delete uploaded file
    try:
        if os.path.exists(claim.file_path):
            os.remove(claim.file_path)
    except Exception:
        pass

    await db.delete(claim)

    audit = AuditLog(
        user_id=uuid.UUID(current_user_id),
        action="CLAIM_DELETED",
        resource_type="claim",
        resource_id=claim_id,
    )
    db.add(audit)
    await db.commit()

    return APIResponse(success=True, message="Claim deleted successfully")
