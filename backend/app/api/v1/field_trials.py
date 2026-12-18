from typing import Optional
from fastapi import APIRouter, Depends, File, Form, Query, Response, UploadFile
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user, require_roles
from app.schemas.field_trials import (
    AiEvidenceResponse,
    ObservationOut,
    ReportStatusUpdate,
    TrialCreate,
    TrialDetailResponse,
    TrialListResponse,
    TrialPlotCreate,
    TrialPlotOut,
)
from app.services import field_trial_service
from app.services.field_trial_report import generate_trial_pdf_bytes

router = APIRouter(prefix="/field-trials", tags=["Module 3: Field-Trial Evidence"])


@router.get("", response_model=TrialListResponse)
async def list_field_trials(
    search: Optional[str] = Query(default=None),
    crop: Optional[str] = Query(default=None),
    region: Optional[str] = Query(default=None),
    status: Optional[str] = Query(default=None),
    current_user: dict = Depends(get_current_user),
    db: Optional[Session] = Depends(get_db),
) -> TrialListResponse:
    return field_trial_service.list_trials(
        db,
        search=search,
        crop=crop,
        region=region,
        status_filter=status,
    )


@router.post("", response_model=TrialDetailResponse)
async def create_field_trial(
    payload: TrialCreate,
    current_user: dict = Depends(require_roles("admin", "analyst")),
    db: Optional[Session] = Depends(get_db),
) -> TrialDetailResponse:
    return field_trial_service.create_trial(
        db,
        payload=payload,
        user_id=current_user.get("sub"),
        user_email=current_user.get("email"),
    )


@router.get("/{trial_id}", response_model=TrialDetailResponse)
async def get_field_trial(
    trial_id: str,
    current_user: dict = Depends(get_current_user),
    db: Optional[Session] = Depends(get_db),
) -> TrialDetailResponse:
    return field_trial_service.get_trial_detail(db, trial_id)


@router.post("/{trial_id}/plots", response_model=TrialPlotOut)
async def add_trial_plot(
    trial_id: str,
    payload: TrialPlotCreate,
    current_user: dict = Depends(require_roles("admin", "analyst")),
    db: Optional[Session] = Depends(get_db),
) -> TrialPlotOut:
    return field_trial_service.add_plot(
        db,
        trial_id=trial_id,
        payload=payload,
        user_id=current_user.get("sub"),
        user_email=current_user.get("email"),
    )


@router.post("/{trial_id}/observations", response_model=ObservationOut)
async def add_trial_observation(
    trial_id: str,
    observation_date: str = Form(...),
    plot_id: Optional[str] = Form(default=None),
    crop_growth_stage: Optional[str] = Form(default=None),
    pest_incidence_pct: Optional[float] = Form(default=None),
    disease_severity_pct: Optional[float] = Form(default=None),
    yield_kg_ha: Optional[float] = Form(default=None),
    weather_summary: Optional[str] = Form(default=None),
    researcher_notes: Optional[str] = Form(default=None),
    file: Optional[UploadFile] = File(default=None),
    current_user: dict = Depends(require_roles("admin", "analyst")),
    db: Optional[Session] = Depends(get_db),
) -> ObservationOut:
    file_bytes = await file.read() if file is not None else None
    return field_trial_service.add_observation(
        db,
        trial_id=trial_id,
        plot_id=plot_id,
        observation_date=observation_date,
        crop_growth_stage=crop_growth_stage,
        pest_incidence_pct=pest_incidence_pct,
        disease_severity_pct=disease_severity_pct,
        yield_kg_ha=yield_kg_ha,
        weather_summary=weather_summary,
        researcher_notes=researcher_notes,
        attachment_filename=file.filename if file else None,
        attachment_content_type=file.content_type if file else None,
        attachment_bytes=file_bytes,
        user_id=current_user.get("sub"),
        user_email=current_user.get("email"),
    )


@router.get("/{trial_id}/observations/{obs_id}/attachment")
async def download_observation_attachment(
    trial_id: str,
    obs_id: str,
    current_user: dict = Depends(get_current_user),
    db: Optional[Session] = Depends(get_db),
) -> Response:
    data, filename = field_trial_service.get_observation_attachment(db, trial_id, obs_id)
    return Response(
        content=data,
        media_type="application/octet-stream",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.post("/{trial_id}/ai-evidence", response_model=AiEvidenceResponse)
async def generate_trial_ai_evidence(
    trial_id: str,
    current_user: dict = Depends(get_current_user),
    db: Optional[Session] = Depends(get_db),
) -> AiEvidenceResponse:
    return field_trial_service.generate_ai_evidence_summary(
        db,
        trial_id=trial_id,
        user_id=current_user.get("sub"),
        user_email=current_user.get("email"),
    )


@router.patch("/{trial_id}/report-status", response_model=TrialDetailResponse)
async def update_trial_report_status(
    trial_id: str,
    payload: ReportStatusUpdate,
    current_user: dict = Depends(require_roles("admin")),
    db: Optional[Session] = Depends(get_db),
) -> TrialDetailResponse:
    return field_trial_service.update_report_status(
        db,
        trial_id=trial_id,
        report_status=payload.report_status,
        user_id=current_user.get("sub"),
        user_email=current_user.get("email"),
    )


@router.get("/{trial_id}/report/pdf")
async def download_trial_pdf_report(
    trial_id: str,
    current_user: dict = Depends(get_current_user),
    db: Optional[Session] = Depends(get_db),
) -> Response:
    detail = field_trial_service.get_trial_detail(db, trial_id)
    pdf_bytes = generate_trial_pdf_bytes(detail)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{detail.trial_code}-evidence-report.pdf"'
        },
    )
