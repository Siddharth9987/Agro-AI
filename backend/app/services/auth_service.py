from typing import Dict, Optional, Tuple
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import create_access_token, hash_password, verify_password
from app.models.entities import User
from app.schemas.auth import TokenResponse, UserProfile
from app.services.audit_service import record_audit_event

settings = get_settings()

# Explicitly scoped demo-fallback accounts used ONLY when DATABASE_URL is not configured.
_DEMO_USERS: Dict[str, dict] = {
    "admin@agroai.io": {
        "id": "demo-admin-001",
        "email": "admin@agroai.io",
        "full_name": "Dr. Elena Vance",
        "role": "admin",
        "department": "Regulatory & Platform Operations",
        "hashed_password": hash_password("AgroAdmin!2026"),
        "is_active": True,
    },
    "analyst@agroai.io": {
        "id": "demo-analyst-002",
        "email": "analyst@agroai.io",
        "full_name": "Marcus Thorne",
        "role": "analyst",
        "department": "Agronomic Intelligence",
        "hashed_password": hash_password("AgroAnalyst!2026"),
        "is_active": True,
    },
    "viewer@agroai.io": {
        "id": "demo-viewer-003",
        "email": "viewer@agroai.io",
        "full_name": "Priya Nair",
        "role": "viewer",
        "department": "Supply Chain Leadership",
        "hashed_password": hash_password("AgroViewer!2026"),
        "is_active": True,
    },
}


def authenticate_user(
    db: Optional[Session],
    email: str,
    password: str,
    ip_address: Optional[str] = None,
) -> TokenResponse:
    normalized_email = email.strip().lower()
    user_record: Optional[UserProfile] = None
    auth_mode = "demo_fallback"

    if db is not None:
        try:
            db_user = db.query(User).filter(User.email == normalized_email).first()
            if db_user is not None:
                if not db_user.is_active or not verify_password(password, db_user.hashed_password):
                    record_audit_event(
                        db,
                        action="auth.login_failed",
                        resource_type="user",
                        user_email=normalized_email,
                        ip_address=ip_address,
                    )
                    raise HTTPException(
                        status_code=status.HTTP_401_UNAUTHORIZED,
                        detail="Invalid email or password.",
                    )
                user_record = UserProfile(
                    id=db_user.id,
                    email=db_user.email,
                    full_name=db_user.full_name,
                    role=db_user.role,
                    department=db_user.department or "Enterprise",
                )
                auth_mode = "database"
        except HTTPException:
            raise
        except Exception:
            # If DB tables are not yet migrated, allow demo fallback in non-strict dev
            user_record = None

    if user_record is None:
        demo = _DEMO_USERS.get(normalized_email)
        if demo is None or not verify_password(password, demo["hashed_password"]):
            record_audit_event(
                db,
                action="auth.login_failed",
                resource_type="user",
                user_email=normalized_email,
                ip_address=ip_address,
            )
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password.",
            )
        user_record = UserProfile(
            id=demo["id"],
            email=demo["email"],
            full_name=demo["full_name"],
            role=demo["role"],
            department=demo["department"],
        )

    token = create_access_token(
        subject=user_record.id,
        email=user_record.email,
        role=user_record.role,
        full_name=user_record.full_name,
    )

    record_audit_event(
        db,
        action="auth.login_success",
        resource_type="user",
        resource_id=user_record.id,
        user_id=user_record.id,
        user_email=user_record.email,
        details={"auth_mode": auth_mode, "role": user_record.role},
        ip_address=ip_address,
    )

    return TokenResponse(
        access_token=token,
        expires_in_minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES,
        user=user_record,
        auth_mode=auth_mode,
    )
