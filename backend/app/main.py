"""
FakeProof AI — FastAPI Application Entry Point
Sets up the application with all middleware, routes, and startup handlers.
"""

import logging
import time
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
import os

from app.core.config import settings
from app.core.database import init_db, close_db
from app.api.routes import auth, claims, analysis, dashboard, admin, reports

# ── Logging Configuration ─────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.DEBUG if settings.DEBUG else logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)


# ── Application Lifecycle ─────────────────────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Handle startup and shutdown events."""
    logger.info(f"🚀 Starting {settings.APP_NAME} v{settings.APP_VERSION}")
    logger.info(f"Environment: {settings.ENVIRONMENT}")

    # Initialize database tables
    await init_db()
    logger.info("✅ Database initialized")

    # Initialize FAISS index
    try:
        from app.services.faiss_service import get_faiss_index
        index = get_faiss_index()
        logger.info(f"✅ FAISS index ready ({index.ntotal if index else 0} embeddings)")
    except Exception as e:
        logger.warning(f"⚠️ FAISS initialization failed (non-fatal): {e}")

    # Pre-warm ML pipeline
    try:
        from app.ml.pipeline import get_pipeline
        pipeline = get_pipeline()
        logger.info("✅ ML pipeline initialized")
    except Exception as e:
        logger.warning(f"⚠️ ML pipeline warm-up failed (non-fatal): {e}")

    yield

    # Shutdown
    logger.info("Shutting down FakeProof AI...")
    await close_db()
    logger.info("👋 Shutdown complete")


# ── FastAPI Application ────────────────────────────────────────────────────────
app = FastAPI(
    title="FakeProof AI",
    description=(
        "🛡️ **FakeProof AI** — AI-powered image fraud detection platform for Swiggy.\n\n"
        "Detects AI-generated, manipulated, and reused images across refund claims, "
        "merchant uploads, and delivery proofs.\n\n"
        "**Authentication:** Use `/api/v1/auth/login` to obtain a Bearer token."
    ),
    version=settings.APP_VERSION,
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
)

# ── Middleware ─────────────────────────────────────────────────────────────────

# CORS — allow configured origins
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["*"],
    expose_headers=["X-Process-Time", "X-Request-ID"],
)

# Gzip compression for large responses
app.add_middleware(GZipMiddleware, minimum_size=1000)


# Request timing middleware
@app.middleware("http")
async def add_process_time_header(request: Request, call_next):
    """Add X-Process-Time header to all responses."""
    start_time = time.time()
    response = await call_next(request)
    process_time = (time.time() - start_time) * 1000
    response.headers["X-Process-Time"] = f"{process_time:.2f}ms"
    return response


# ── Global Exception Handlers ─────────────────────────────────────────────────
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Catch-all exception handler — never expose internal details in production."""
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    if settings.DEBUG:
        return JSONResponse(
            status_code=500,
            content={"success": False, "message": str(exc), "type": type(exc).__name__},
        )
    return JSONResponse(
        status_code=500,
        content={"success": False, "message": "Internal server error. Please try again."},
    )


# ── API Routes ─────────────────────────────────────────────────────────────────
API_PREFIX = "/api/v1"

app.include_router(auth.router, prefix=API_PREFIX)
app.include_router(claims.router, prefix=API_PREFIX)
app.include_router(analysis.router, prefix=API_PREFIX)
app.include_router(dashboard.router, prefix=API_PREFIX)
app.include_router(admin.router, prefix=API_PREFIX)
app.include_router(reports.router, prefix=API_PREFIX)


# ── Static Files ───────────────────────────────────────────────────────────────
# Serve uploaded images and heatmaps
for dir_path in [settings.UPLOAD_DIR, settings.HEATMAP_DIR, settings.REPORTS_DIR]:
    os.makedirs(dir_path, exist_ok=True)


# ── Health Check ───────────────────────────────────────────────────────────────
@app.get("/health", tags=["System"])
async def health_check():
    """System health check endpoint."""
    return {
        "status": "healthy",
        "service": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "environment": settings.ENVIRONMENT,
    }


@app.get("/", tags=["System"])
async def root():
    """API root — redirects to documentation."""
    return {
        "message": f"Welcome to {settings.APP_NAME} API",
        "version": settings.APP_VERSION,
        "docs": "/docs",
        "health": "/health",
    }
