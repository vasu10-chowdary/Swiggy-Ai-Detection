"""
FakeProof AI — Core Configuration
Loads environment variables with Pydantic Settings for type safety.
"""

from pydantic_settings import BaseSettings
from typing import List
import os


class Settings(BaseSettings):
    # ── Application ──────────────────────────────────────────────────────────
    APP_NAME: str = "FakeProof AI"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    ENVIRONMENT: str = "development"  # development | staging | production

    # ── Security & Auth ───────────────────────────────────────────────────────
    SECRET_KEY: str = "CHANGE_ME_IN_PRODUCTION_USE_STRONG_RANDOM_KEY"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # ── Database ──────────────────────────────────────────────────────────────
    DATABASE_URL: str = "postgresql+asyncpg://fakeproof:fakeproof_pass@localhost:5432/fakeproofdb"
    DATABASE_POOL_SIZE: int = 10
    DATABASE_MAX_OVERFLOW: int = 20

    # ── FAISS Vector Store ────────────────────────────────────────────────────
    FAISS_INDEX_PATH: str = "./data/faiss_index"
    FAISS_EMBEDDING_DIM: int = 512  # CLIP ViT-B/32 output dim

    # ── File Storage ─────────────────────────────────────────────────────────
    UPLOAD_DIR: str = "./data/uploads"
    HEATMAP_DIR: str = "./data/heatmaps"
    REPORTS_DIR: str = "./data/reports"
    MAX_FILE_SIZE_MB: int = 20
    ALLOWED_EXTENSIONS: List[str] = ["jpg", "jpeg", "png", "webp"]

    # ── ML Models ─────────────────────────────────────────────────────────────
    CLIP_MODEL_NAME: str = "openai/clip-vit-base-patch32"
    USE_GPU: bool = False  # Set True for production GPU instances

    # ── Rate Limiting ─────────────────────────────────────────────────────────
    RATE_LIMIT_REQUESTS: int = 100
    RATE_LIMIT_WINDOW_SECONDS: int = 60

    # ── CORS ──────────────────────────────────────────────────────────────────
    CORS_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://localhost:5173",
        "http://localhost:8080",
    ]

    # ── Fraud Detection Thresholds ────────────────────────────────────────────
    FRAUD_HIGH_THRESHOLD: float = 0.75
    FRAUD_MEDIUM_THRESHOLD: float = 0.45
    FRAUD_LOW_THRESHOLD: float = 0.20
    DUPLICATE_SIMILARITY_THRESHOLD: float = 0.92  # Cosine similarity

    # ── Notifications ─────────────────────────────────────────────────────────
    NOTIFY_ON_HIGH_RISK: bool = True
    NOTIFY_ON_CRITICAL: bool = True

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = True


# Singleton settings instance
settings = Settings()

# Ensure required directories exist at startup
for directory in [
    settings.UPLOAD_DIR,
    settings.HEATMAP_DIR,
    settings.REPORTS_DIR,
    settings.FAISS_INDEX_PATH,
]:
    os.makedirs(directory, exist_ok=True)
