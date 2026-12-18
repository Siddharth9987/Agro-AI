import logging
from typing import Any, Dict, Optional
from sqlalchemy.orm import Session

from app.models.entities import AuditLog

logger = logging.getLogger("agroai.audit")


def record_audit_event(
    db: Optional[Session],
    *,
    action: str,
    resource_type: str,
    resource_id: Optional[str] = None,
    user_id: Optional[str] = None,
    user_email: Optional[str] = None,
    details: Optional[Dict[str, Any]] = None,
    ip_address: Optional[str] = None,
) -> None:
    """Persist an audit log entry to PostgreSQL when available, or log safely."""
    if db is None:
        logger.info(
            "AUDIT [demo_fallback] action=%s resource=%s:%s user=%s",
            action,
            resource_type,
            resource_id or "-",
            user_email or "anonymous",
        )
        return

    try:
        entry = AuditLog(
            user_id=user_id,
            user_email=user_email,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            details=details,
            ip_address=ip_address,
        )
        db.add(entry)
        db.commit()
    except Exception as exc:
        db.rollback()
        logger.warning("Failed to persist audit log (%s): %s", action, exc)
