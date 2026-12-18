from typing import Generator, Optional
import logging
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session, sessionmaker, declarative_base

from app.core.config import get_settings

logger = logging.getLogger("agroai.database")
settings = get_settings()

Base = declarative_base()

_engine = None
_SessionLocal = None


def _init_engine() -> None:
    global _engine, _SessionLocal
    if not settings.is_database_configured:
        logger.info("DATABASE_URL not configured; running in demo-fallback mode.")
        return

    db_url = settings.DATABASE_URL
    # Ensure SQLAlchemy uses postgresql+psycopg2 if bare postgres:// is provided
    if db_url.startswith("postgres://"):
        db_url = db_url.replace("postgres://", "postgresql+psycopg2://", 1)
    elif db_url.startswith("postgresql://") and "+psycopg2" not in db_url:
        db_url = db_url.replace("postgresql://", "postgresql+psycopg2://", 1)

    _engine = create_engine(
        db_url,
        pool_pre_ping=True,
        pool_size=5,
        max_overflow=10,
        pool_recycle=300,
    )
    _SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=_engine)


_init_engine()


def get_db() -> Generator[Optional[Session], None, None]:
    """Yield a SQLAlchemy session if database is configured, else None."""
    if _SessionLocal is None:
        yield None
        return
    db = _SessionLocal()
    try:
        yield db
    finally:
        db.close()


def check_database_health() -> dict:
    """Verify PostgreSQL connectivity without raising unhandled exceptions."""
    if _engine is None:
        return {
            "configured": False,
            "status": "demo_fallback",
            "message": "DATABASE_URL not set; using synthetic demo data.",
        }
    try:
        with _engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return {
            "configured": True,
            "status": "connected",
            "message": "PostgreSQL connection healthy.",
        }
    except Exception as exc:
        logger.warning("Database health check failed: %s", exc)
        return {
            "configured": True,
            "status": "error",
            "message": "Database connection failed.",
        }


def get_storage_health() -> dict:
    """Report Supabase Storage configuration readiness."""
    if not settings.is_supabase_storage_configured:
        return {
            "configured": False,
            "bucket": settings.SUPABASE_STORAGE_BUCKET,
            "status": "not_configured",
        }
    return {
        "configured": True,
        "bucket": settings.SUPABASE_STORAGE_BUCKET,
        "status": "ready",
    }
