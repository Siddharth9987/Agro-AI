from typing import Optional
from fastapi import APIRouter, Depends, File, Form, Query, Request, Response, UploadFile
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user, require_roles
from app.schemas.regulatory import (
    CompareRequest,
    CompareResponse,
    RegulatoryDocumentDetail,
    RegulatoryLibraryResponse,
    RegulatoryQARequest,
    RegulatoryQAResponse,
)
from app.services import regulatory_service

router = APIRouter(prefix="/regulatory", tags=["Module 1: Regulatory Intelligence"])


@router.get("/documents", response_model=RegulatoryLibraryResponse)
async def list_regulatory_documents(
    search: Optional[str] = Query(default=None),
    doc_type: Optional[str] = Query(default=None),
    jurisdiction: Optional[str] = Query(default=None),
    current_user: dict = Depends(get_current_user),
    db: Optional[Session] = Depends(get_db),
) -> RegulatoryLibraryResponse:
    return regulatory_service.list_documents(
        db,
        search=search,
        doc_type=doc_type,
        jurisdiction=jurisdiction,
    )


@router.post("/documents/upload", response_model=RegulatoryDocumentDetail)
async def upload_regulatory_document(
    request: Request,
    file: UploadFile = File(...),
    title: str = Form(...),
    doc_type: str = Form("EPA_Label"),
    jurisdiction: str = Form("Global"),
    current_user: dict = Depends(require_roles("admin", "analyst")),
    db: Optional[Session] = Depends(get_db),
) -> RegulatoryDocumentDetail:
    file_bytes = await file.read()
    client_ip = request.client.host if request.client else None
    return regulatory_service.upload_and_process_document(
        db,
        filename=file.filename or "document.pdf",
        content_type=file.content_type,
        file_bytes=file_bytes,
        title=title,
        doc_type=doc_type,
        jurisdiction=jurisdiction,
        user_id=current_user.get("sub"),
        user_email=current_user.get("email"),
        ip_address=client_ip,
    )


@router.get("/documents/{doc_id}", response_model=RegulatoryDocumentDetail)
async def get_regulatory_document(
    doc_id: str,
    current_user: dict = Depends(get_current_user),
    db: Optional[Session] = Depends(get_db),
) -> RegulatoryDocumentDetail:
    return regulatory_service.get_document_detail(
        db,
        doc_id,
        user_id=current_user.get("sub"),
        user_email=current_user.get("email"),
    )


@router.get("/documents/{doc_id}/pdf")
async def stream_regulatory_pdf(
    doc_id: str,
    current_user: dict = Depends(get_current_user),
    db: Optional[Session] = Depends(get_db),
) -> Response:
    pdf_bytes, filename = regulatory_service.get_document_pdf_bytes(
        db,
        doc_id,
        user_id=current_user.get("sub"),
        user_email=current_user.get("email"),
    )
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'inline; filename="{filename}"'},
    )


@router.post("/qa", response_model=RegulatoryQAResponse)
async def regulatory_qa(
    payload: RegulatoryQARequest,
    current_user: dict = Depends(get_current_user),
    db: Optional[Session] = Depends(get_db),
) -> RegulatoryQAResponse:
    return regulatory_service.ask_regulatory_question(
        db,
        question=payload.question,
        document_id=payload.document_id,
        user_id=current_user.get("sub"),
        user_email=current_user.get("email"),
    )


@router.post("/compare", response_model=CompareResponse)
async def compare_regulatory_documents(
    payload: CompareRequest,
    current_user: dict = Depends(get_current_user),
    db: Optional[Session] = Depends(get_db),
) -> CompareResponse:
    return regulatory_service.compare_documents(
        db,
        document_ids=payload.document_ids,
        user_id=current_user.get("sub"),
        user_email=current_user.get("email"),
    )
