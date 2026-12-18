from typing import Optional
from fastapi import APIRouter, Depends, File, Form, Query, Response, UploadFile
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user, require_roles
from app.schemas.incidents import (
    IncidentAiEvidenceResponse,
    IncidentCaseDetail,
    IncidentEventOut,
    IncidentOverviewResponse,
    IncidentUpdateRequest,
)
from app.services import incident_service
from app.services.incident_report import generate_incident_pdf_bytes

router = APIRouter(prefix="/incidents", tags=["Module 4: Customer Complaints & Incidents"])


@router.get("", response_model=IncidentOverviewResponse)
async def list_incidents(
    search: Optional[str] = Query(default=None),
    category: Optional[str] = Query(default=None),
    severity: Optional[str] = Query(default=None),
    status: Optional[str] = Query(default=None),
    current_user: dict = Depends(get_current_user),
    db: Optional[Session] = Depends(get_db),
) -> IncidentOverviewResponse:
    return incident_service.get_incidents_overview(
        db,
        search=search,
        category=category,
        severity=severity,
        status_filter=status,
    )


@router.post("", response_model=IncidentCaseDetail)
async def register_incident(
    customer_name: str = Form(...),
    customer_contact: Optional[str] = Form(default=None),
    product_name: str = Form(...),
    batch_lot_number: Optional[str] = Form(default=None),
    crop: Optional[str] = Form(default=None),
    region: str = Form(...),
    incident_date: str = Form(...),
    description: str = Form(...),
    category: Optional[str] = Form(default="auto"),
    run_ai_classification: bool = Form(default=True),
    file: Optional[UploadFile] = File(default=None),
    current_user: dict = Depends(require_roles("admin", "analyst")),
    db: Optional[Session] = Depends(get_db),
) -> IncidentCaseDetail:
    file_bytes = await file.read() if file is not None else None
    return incident_service.register_complaint(
        db,
        customer_name=customer_name,
        customer_contact=customer_contact,
        product_name=product_name,
        batch_lot_number=batch_lot_number,
        crop=crop,
        region=region,
        incident_date=incident_date,
        description=description,
        category=category,
        run_ai_classification=run_ai_classification,
        attachment_filename=file.filename if file else None,
        attachment_content_type=file.content_type if file else None,
        attachment_bytes=file_bytes,
        user_id=current_user.get("sub"),
        user_email=current_user.get("email"),
    )


@router.get("/{case_id}", response_model=IncidentCaseDetail)
async def get_incident(
    case_id: str,
    current_user: dict = Depends(get_current_user),
    db: Optional[Session] = Depends(get_db),
) -> IncidentCaseDetail:
    return incident_service.get_case_detail(db, case_id)


@router.patch("/{case_id}", response_model=IncidentCaseDetail)
async def update_incident(
    case_id: str,
    payload: IncidentUpdateRequest,
    current_user: dict = Depends(require_roles("admin", "analyst")),
    db: Optional[Session] = Depends(get_db),
) -> IncidentCaseDetail:
    return incident_service.update_case(
        db,
        case_id=case_id,
        payload=payload,
        user_id=current_user.get("sub"),
        user_email=current_user.get("email"),
    )


@router.post("/{case_id}/events", response_model=IncidentEventOut)
async def add_incident_event(
    case_id: str,
    note: str = Form(...),
    event_type: str = Form("investigation_note"),
    file: Optional[UploadFile] = File(default=None),
    current_user: dict = Depends(require_roles("admin", "analyst")),
    db: Optional[Session] = Depends(get_db),
) -> IncidentEventOut:
    file_bytes = await file.read() if file is not None else None
    return incident_service.add_case_event(
        db,
        case_id=case_id,
        note=note,
        event_type=event_type,
        attachment_filename=file.filename if file else None,
        attachment_content_type=file.content_type if file else None,
        attachment_bytes=file_bytes,
        user_id=current_user.get("sub"),
        user_email=current_user.get("email"),
    )


@router.get("/{case_id}/events/{event_id}/attachment")
async def download_incident_attachment(
    case_id: str,
    event_id: str,
    current_user: dict = Depends(get_current_user),
    db: Optional[Session] = Depends(get_db),
) -> Response:
    data, filename = incident_service.get_event_attachment(db, case_id, event_id)
    return Response(
        content=data,
        media_type="application/octet-stream",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.post("/{case_id}/ai-evidence", response_model=IncidentAiEvidenceResponse)
async def incident_ai_evidence(
    case_id: str,
    current_user: dict = Depends(get_current_user),
    db: Optional[Session] = Depends(get_db),
) -> IncidentAiEvidenceResponse:
    return incident_service.generate_incident_ai_evidence(
        db,
        case_id=case_id,
        user_id=current_user.get("sub"),
        user_email=current_user.get("email"),
    )


@router.get("/{case_id}/report/pdf")
async def download_incident_pdf_report(
    case_id: str,
    current_user: dict = Depends(get_current_user),
    db: Optional[Session] = Depends(get_db),
) -> Response:
    detail = incident_service.get_case_detail(db, case_id)
    pdf_bytes = generate_incident_pdf_bytes(detail)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{detail.case_number}-case-report.pdf"'
        },
    )
