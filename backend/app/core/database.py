"""
FakeProof AI — Database Configuration
Async SQLAlchemy engine with connection pooling for PostgreSQL.
"""

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy import event
from app.core.config import settings
import logging

logger = logging.getLogger(__name__)


class Base(DeclarativeBase):
    """Base class for all SQLAlchemy ORM models."""
    pass


# ── Async Engine ──────────────────────────────────────────────────────────────
is_sqlite = settings.DATABASE_URL.startswith("sqlite")
engine_kwargs = {
    "pool_pre_ping": True,
    "pool_recycle": 3600,
    "echo": settings.DEBUG,
}
if not is_sqlite:
    engine_kwargs["pool_size"] = settings.DATABASE_POOL_SIZE
    engine_kwargs["max_overflow"] = settings.DATABASE_MAX_OVERFLOW

engine = create_async_engine(
    settings.DATABASE_URL,
    **engine_kwargs
)

# ── Session Factory ───────────────────────────────────────────────────────────
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,      # Keep model instances usable after commit
    autocommit=False,
    autoflush=False,
)


async def get_db() -> AsyncSession:
    """
    FastAPI dependency that yields an async database session.
    Automatically closes session on completion or error.
    """
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


async def init_db():
    """
    Create all tables in the database.
    Called on application startup.
    """
    async with engine.begin() as conn:
        # Import all models to ensure they're registered with Base
        from app.models import user, claim, analysis, embedding, audit  # noqa: F401
        await conn.run_sync(Base.metadata.create_all)
        logger.info("Database tables initialized successfully")


async def close_db():
    """Dispose database engine connections on shutdown."""
    await engine.dispose()
    logger.info("Database connections closed")
