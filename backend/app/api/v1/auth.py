from typing import Optional
from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.schemas.auth import LoginRequest, TokenResponse
from app.services.auth_service import authenticate_user

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/login", response_model=TokenResponse)
async def login(
    payload: LoginRequest,
    request: Request,
    db: Optional[Session] = Depends(get_db),
) -> TokenResponse:
    client_ip = request.client.host if request.client else None
    return authenticate_user(db, payload.email, payload.password, ip_address=client_ip)


@router.get("/me")
async def get_me(current_user: dict = Depends(get_current_user)) -> dict:
    return {
        "id": current_user.get("sub"),
        "email": current_user.get("email"),
        "full_name": current_user.get("name"),
        "role": current_user.get("role"),
    }
