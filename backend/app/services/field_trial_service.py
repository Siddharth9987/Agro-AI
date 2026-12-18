import re
import uuid
from typing import List, Optional, Tuple
from fastapi import HTTPException
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.models.entities import FieldTrial, FieldTrialObservation, FieldTrialPlot
from app.schemas.field_trials import (
    AiEvidenceResponse,
    ObservationOut,
    TrialCreate,
    TrialDetailResponse,
    TrialListResponse,
    TrialPlotCreate,
    TrialPlotOut,
    TrialSummary,
)
from app.services.audit_service import record_audit_event
from app.services.field_trial_analysis import analyze_trial_treatments
from app.services.qwen_client import (
    _call_active_llm,
    get_active_provider_metadata,
    is_ollama_active,
    is_qwen_cloud_active,
)
from app.services.storage_service import (
    SupabaseStorageError,
    download_object_from_storage,
    upload_object_to_storage,
)

MAX_ATTACHMENT_BYTES = 10 * 1024 * 1024  # 10 MB
ALLOWED_EXTENSIONS = (".png", ".jpg", ".jpeg", ".pdf", ".csv", ".txt")


def _ensure_demo_trials_seed(db: Session, tenant_id: str = "enterprise_default") -> None:
    """Seed realistic synthetic field-trial records if field_trials is empty."""
    if db.query(FieldTrial).count() > 0:
        return

    t1 = FieldTrial(
        id="demo-ft-001",
        trial_code="FT-2026-SOY-01",
        title="Azoxystrobin 250 SC — Asian Soybean Rust Efficacy (Synthetic Demo)",
        crop="Soybean",
        region="LATAM South",
        location="Londrina, Paraná, Brazil",
        product_name="Azoxystrobin 250 SC",
        active_ingredient="Azoxystrobin (250 g/L)",
        methodology="Randomized Complete Block Design (RCBD), 4 plots across 2 groups (Untreated Control vs Foliar Treatment at R1/R3), 25 sqm per plot.",
        start_date="2026-01-15",
        end_date="2026-04-10",
        responsible_researcher="Dr. Camila Rocha",
        efficacy_pct=82.86,
        status="analyzed",
        report_status="draft",
        tenant_id=tenant_id,
        is_demo_data=True,
        created_by="system_seed",
    )
    t2 = FieldTrial(
        id="demo-ft-002",
        trial_code="FT-2026-WHT-02",
        title="Chlorantraniliprole 200 SC — Stem Borer Control (Synthetic Demo)",
        crop="Wheat",
        region="EU Central",
        location="Magdeburg, Germany",
        product_name="Chlorantraniliprole 200 SC",
        active_ingredient="Chlorantraniliprole (200 g/L)",
        methodology="Split-plot replicated trial evaluating foliar application at BBCH 31. Note: Yield harvest pending.",
        start_date="2026-03-10",
        end_date=None,
        responsible_researcher="Dr. Lukas Weber",
        efficacy_pct=None,
        status="in_progress",
        report_status="draft",
        tenant_id=tenant_id,
        is_demo_data=True,
        created_by="system_seed",
    )
    db.add_all([t1, t2])
    db.flush()

    plots = [
        FieldTrialPlot(
            id="demo-plot-01",
            trial_id=t1.id,
            plot_code="P1-CTRL",
            group_type="control",
            treatment_name="Untreated Control",
            dosage="0 mL/ha",
            replicate_number=1,
            plot_area_sqm=25.0,
            soil_type="Oxisol Clay",
        ),
        FieldTrialPlot(
            id="demo-plot-02",
            trial_id=t1.id,
            plot_code="P2-TRT-A",
            group_type="treatment",
            treatment_name="Azoxystrobin 250 SC",
            dosage="300 mL/ha",
            replicate_number=1,
            plot_area_sqm=25.0,
            soil_type="Oxisol Clay",
        ),
        FieldTrialPlot(
            id="demo-plot-03",
            trial_id=t2.id,
            plot_code="W1-CTRL",
            group_type="control",
            treatment_name="Untreated Control",
            dosage="0 mL/ha",
            replicate_number=1,
            plot_area_sqm=30.0,
            soil_type="Loam",
        ),
        FieldTrialPlot(
            id="demo-plot-04",
            trial_id=t2.id,
            plot_code="W2-TRT-A",
            group_type="treatment",
            treatment_name="Chlorantraniliprole 200 SC",
            dosage="150 mL/ha",
            replicate_number=1,
            plot_area_sqm=30.0,
            soil_type="Loam",
        ),
    ]
    db.add_all(plots)
    db.flush()

    observations = [
        FieldTrialObservation(
            id="demo-obs-01",
            trial_id=t1.id,
            plot_id="demo-plot-01",
            observation_date="2026-02-20",
            crop_growth_stage="R3 (Beginning Pod)",
            pest_incidence_pct=18.0,
            disease_severity_pct=35.0,
            yield_kg_ha=2840.0,
            weather_summary="26C, 78% RH, light morning dew",
            researcher_notes="Severe Phakopsora pachyrhizi uredinia lesions on lower and mid canopy.",
            recorded_by="Dr. Camila Rocha",
        ),
        FieldTrialObservation(
            id="demo-obs-02",
            trial_id=t1.id,
            plot_id="demo-plot-02",
            observation_date="2026-02-20",
            crop_growth_stage="R3 (Beginning Pod)",
            pest_incidence_pct=6.0,
            disease_severity_pct=6.0,
            yield_kg_ha=3690.0,
            weather_summary="26C, 78% RH, light morning dew",
            researcher_notes="Clean upper canopy; minimal chlorosis, no phytotoxicity observed.",
            recorded_by="Dr. Camila Rocha",
        ),
        FieldTrialObservation(
            id="demo-obs-03",
            trial_id=t2.id,
            plot_id="demo-plot-04",
            observation_date="2026-04-12",
            crop_growth_stage="BBCH 39 (Flag Leaf)",
            pest_incidence_pct=4.5,
            disease_severity_pct=3.0,
            yield_kg_ha=None,
            weather_summary="16C, overcast",
            researcher_notes="Control plot assessment pending due to field access delay; yield not yet harvested.",
            recorded_by="Dr. Lukas Weber",
        ),
    ]
    db.add_all(observations)
    db.commit()


def _to_summary(
    trial: FieldTrial,
    plots: List[FieldTrialPlot],
    observations: List[FieldTrialObservation],
) -> TrialSummary:
    return TrialSummary(
        id=trial.id,
        trial_code=trial.trial_code,
        title=trial.title or trial.trial_code,
        crop=trial.crop,
        region=trial.region,
        location=trial.location or "-",
        product_name=trial.product_name or "-",
        active_ingredient=trial.active_ingredient or "-",
        start_date=trial.start_date or "-",
        end_date=trial.end_date,
        responsible_researcher=trial.responsible_researcher or "-",
        efficacy_pct=float(trial.efficacy_pct) if trial.efficacy_pct is not None else None,
        status=trial.status,
        report_status=trial.report_status or "draft",
        is_demo_data=bool(trial.is_demo_data),
        plot_count=len(plots),
        observation_count=len(observations),
        created_at=trial.created_at.isoformat() if trial.created_at else "",
    )


def list_trials(
    db: Optional[Session],
    *,
    search: Optional[str] = None,
    crop: Optional[str] = None,
    region: Optional[str] = None,
    status_filter: Optional[str] = None,
    tenant_id: str = "enterprise_default",
) -> TrialListResponse:
    if db is None:
        raise HTTPException(status_code=503, detail="PostgreSQL database unavailable.")
    _ensure_demo_trials_seed(db, tenant_id=tenant_id)

    query = db.query(FieldTrial).filter(FieldTrial.tenant_id == tenant_id)
    if search and search.strip():
        term = f"%{search.strip()}%"
        query = query.filter(
            or_(
                FieldTrial.trial_code.ilike(term),
                FieldTrial.title.ilike(term),
                FieldTrial.product_name.ilike(term),
                FieldTrial.active_ingredient.ilike(term),
                FieldTrial.crop.ilike(term),
            )
        )
    if crop and crop != "All":
        query = query.filter(FieldTrial.crop == crop)
    if region and region != "All":
        query = query.filter(FieldTrial.region == region)
    if status_filter and status_filter != "All":
        query = query.filter(FieldTrial.status == status_filter)

    trials = query.order_by(FieldTrial.created_at.desc()).all()
    items: List[TrialSummary] = []
    for t in trials:
        plots = db.query(FieldTrialPlot).filter(FieldTrialPlot.trial_id == t.id).all()
        obs = db.query(FieldTrialObservation).filter(FieldTrialObservation.trial_id == t.id).all()
        items.append(_to_summary(t, plots, obs))
    return TrialListResponse(total=len(items), items=items)


def create_trial(
    db: Optional[Session],
    *,
    payload: TrialCreate,
    user_id: Optional[str],
    user_email: Optional[str],
    tenant_id: str = "enterprise_default",
) -> TrialDetailResponse:
    if db is None:
        raise HTTPException(status_code=503, detail="PostgreSQL database unavailable.")

    trial_code = (
        payload.trial_code.strip().upper()
        if payload.trial_code and payload.trial_code.strip()
        else f"FT-2026-{uuid.uuid4().hex[:6].upper()}"
    )
    if db.query(FieldTrial).filter(FieldTrial.trial_code == trial_code).first():
        raise HTTPException(status_code=400, detail=f"Trial code '{trial_code}' already exists.")

    trial = FieldTrial(
        id=str(uuid.uuid4()),
        trial_code=trial_code,
        title=payload.title.strip(),
        crop=payload.crop.strip(),
        region=payload.region.strip(),
        location=payload.location.strip(),
        product_name=payload.product_name.strip(),
        active_ingredient=payload.active_ingredient.strip(),
        methodology=payload.methodology,
        start_date=payload.start_date,
        end_date=payload.end_date,
        responsible_researcher=payload.responsible_researcher.strip(),
        status="active",
        report_status="draft",
        tenant_id=tenant_id,
        is_demo_data=False,
        created_by=user_email,
    )
    db.add(trial)
    db.commit()
    db.refresh(trial)

    record_audit_event(
        db,
        action="field_trial.created",
        resource_type="field_trial",
        resource_id=trial.id,
        user_id=user_id,
        user_email=user_email,
        details={"trial_code": trial.trial_code},
    )
    return get_trial_detail(db, trial.id, tenant_id=tenant_id)


def get_trial_detail(
    db: Optional[Session],
    trial_id: str,
    *,
    tenant_id: str = "enterprise_default",
) -> TrialDetailResponse:
    if db is None:
        raise HTTPException(status_code=503, detail="PostgreSQL database unavailable.")
    _ensure_demo_trials_seed(db, tenant_id=tenant_id)

    trial = (
        db.query(FieldTrial)
        .filter(FieldTrial.id == trial_id, FieldTrial.tenant_id == tenant_id)
        .first()
    )
    if trial is None:
        raise HTTPException(status_code=404, detail="Field trial not found.")

    plots = (
        db.query(FieldTrialPlot)
        .filter(FieldTrialPlot.trial_id == trial.id)
        .order_by(FieldTrialPlot.group_type, FieldTrialPlot.plot_code)
        .all()
    )
    observations = (
        db.query(FieldTrialObservation)
        .filter(FieldTrialObservation.trial_id == trial.id)
        .order_by(FieldTrialObservation.observation_date.desc(), FieldTrialObservation.created_at.desc())
        .all()
    )

    analysis = analyze_trial_treatments(plots, observations)

    # Sync primary treatment efficacy onto FieldTrial if valid
    treat_effs = [c.abbotts_efficacy_pct for c in analysis.comparisons if c.group_type == "treatment" and c.abbotts_efficacy_pct is not None]
    if treat_effs:
        trial.efficacy_pct = treat_effs[0]
        db.commit()

    plot_map = {p.id: p for p in plots}
    obs_out = [
        ObservationOut(
            id=o.id,
            trial_id=o.trial_id,
            plot_id=o.plot_id,
            plot_code=plot_map[o.plot_id].plot_code if o.plot_id in plot_map else None,
            group_type=plot_map[o.plot_id].group_type if o.plot_id in plot_map else None,
            treatment_name=plot_map[o.plot_id].treatment_name if o.plot_id in plot_map else None,
            observation_date=o.observation_date,
            crop_growth_stage=o.crop_growth_stage,
            pest_incidence_pct=float(o.pest_incidence_pct) if o.pest_incidence_pct is not None else None,
            disease_severity_pct=float(o.disease_severity_pct) if o.disease_severity_pct is not None else None,
            yield_kg_ha=float(o.yield_kg_ha) if o.yield_kg_ha is not None else None,
            weather_summary=o.weather_summary,
            researcher_notes=o.researcher_notes,
            attachment_name=o.attachment_name,
            has_attachment=bool(o.attachment_path),
            recorded_by=o.recorded_by,
            created_at=o.created_at.isoformat() if o.created_at else "",
        )
        for o in observations
    ]

    plots_out = [
        TrialPlotOut(
            id=p.id,
            trial_id=p.trial_id,
            plot_code=p.plot_code,
            group_type=p.group_type,
            treatment_name=p.treatment_name,
            dosage=p.dosage,
            replicate_number=p.replicate_number,
            plot_area_sqm=float(p.plot_area_sqm) if p.plot_area_sqm is not None else None,
            soil_type=p.soil_type,
        )
        for p in plots
    ]

    summary = _to_summary(trial, plots, observations)
    return TrialDetailResponse(
        **summary.model_dump(),
        methodology=trial.methodology,
        plots=plots_out,
        observations=obs_out,
        analysis=analysis,
    )


def add_plot(
    db: Optional[Session],
    *,
    trial_id: str,
    payload: TrialPlotCreate,
    user_id: Optional[str],
    user_email: Optional[str],
    tenant_id: str = "enterprise_default",
) -> TrialPlotOut:
    if db is None:
        raise HTTPException(status_code=503, detail="Database unavailable.")
    trial = db.query(FieldTrial).filter(FieldTrial.id == trial_id, FieldTrial.tenant_id == tenant_id).first()
    if trial is None:
        raise HTTPException(status_code=404, detail="Field trial not found.")

    plot = FieldTrialPlot(
        id=str(uuid.uuid4()),
        trial_id=trial.id,
        plot_code=payload.plot_code.strip(),
        group_type=payload.group_type,
        treatment_name=payload.treatment_name.strip(),
        dosage=payload.dosage,
        replicate_number=payload.replicate_number,
        plot_area_sqm=payload.plot_area_sqm,
        soil_type=payload.soil_type,
    )
    db.add(plot)
    db.commit()
    db.refresh(plot)

    record_audit_event(
        db,
        action="field_trial.plot_added",
        resource_type="field_trial_plot",
        resource_id=plot.id,
        user_id=user_id,
        user_email=user_email,
        details={"trial_id": trial_id, "plot_code": plot.plot_code},
    )

    return TrialPlotOut(
        id=plot.id,
        trial_id=plot.trial_id,
        plot_code=plot.plot_code,
        group_type=plot.group_type,
        treatment_name=plot.treatment_name,
        dosage=plot.dosage,
        replicate_number=plot.replicate_number,
        plot_area_sqm=float(plot.plot_area_sqm) if plot.plot_area_sqm is not None else None,
        soil_type=plot.soil_type,
    )


def add_observation(
    db: Optional[Session],
    *,
    trial_id: str,
    plot_id: Optional[str],
    observation_date: str,
    crop_growth_stage: Optional[str],
    pest_incidence_pct: Optional[float],
    disease_severity_pct: Optional[float],
    yield_kg_ha: Optional[float],
    weather_summary: Optional[str],
    researcher_notes: Optional[str],
    attachment_filename: Optional[str],
    attachment_content_type: Optional[str],
    attachment_bytes: Optional[bytes],
    user_id: Optional[str],
    user_email: Optional[str],
    tenant_id: str = "enterprise_default",
) -> ObservationOut:
    if db is None:
        raise HTTPException(status_code=503, detail="Database unavailable.")
    trial = db.query(FieldTrial).filter(FieldTrial.id == trial_id, FieldTrial.tenant_id == tenant_id).first()
    if trial is None:
        raise HTTPException(status_code=404, detail="Field trial not found.")

    if not re.match(r"^\d{4}-\d{2}-\d{2}$", observation_date):
        raise HTTPException(status_code=400, detail="observation_date must be YYYY-MM-DD.")

    attachment_path: Optional[str] = None
    safe_name: Optional[str] = None

    if attachment_bytes is not None and attachment_filename:
        if len(attachment_bytes) > MAX_ATTACHMENT_BYTES:
            raise HTTPException(status_code=400, detail="Attachment exceeds 10 MB limit.")
        if not attachment_filename.lower().endswith(ALLOWED_EXTENSIONS):
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported attachment type. Allowed: {', '.join(ALLOWED_EXTENSIONS)}",
            )
        safe_name = re.sub(r"[^a-zA-Z0-9._\-]", "_", attachment_filename)
        obs_uuid = str(uuid.uuid4())
        object_path = f"field-trials/{trial.id}/{obs_uuid}_{safe_name}"
        try:
            attachment_path = upload_object_to_storage(
                object_path,
                attachment_bytes,
                content_type=attachment_content_type or "application/octet-stream",
            )
        except SupabaseStorageError as exc:
            raise HTTPException(status_code=500, detail=f"Attachment upload failed: {exc}")

    obs = FieldTrialObservation(
        id=str(uuid.uuid4()),
        trial_id=trial.id,
        plot_id=plot_id or None,
        observation_date=observation_date,
        crop_growth_stage=crop_growth_stage,
        pest_incidence_pct=pest_incidence_pct,
        disease_severity_pct=disease_severity_pct,
        yield_kg_ha=yield_kg_ha,
        weather_summary=weather_summary,
        researcher_notes=researcher_notes,
        attachment_path=attachment_path,
        attachment_name=safe_name,
        recorded_by=user_email,
    )
    db.add(obs)
    db.commit()
    db.refresh(obs)

    record_audit_event(
        db,
        action="field_trial.observation_recorded",
        resource_type="field_trial_observation",
        resource_id=obs.id,
        user_id=user_id,
        user_email=user_email,
        details={"trial_id": trial_id, "has_attachment": bool(attachment_path)},
    )

    return ObservationOut(
        id=obs.id,
        trial_id=obs.trial_id,
        plot_id=obs.plot_id,
        observation_date=obs.observation_date,
        crop_growth_stage=obs.crop_growth_stage,
        pest_incidence_pct=float(obs.pest_incidence_pct) if obs.pest_incidence_pct is not None else None,
        disease_severity_pct=float(obs.disease_severity_pct) if obs.disease_severity_pct is not None else None,
        yield_kg_ha=float(obs.yield_kg_ha) if obs.yield_kg_ha is not None else None,
        weather_summary=obs.weather_summary,
        researcher_notes=obs.researcher_notes,
        attachment_name=obs.attachment_name,
        has_attachment=bool(obs.attachment_path),
        recorded_by=obs.recorded_by,
        created_at=obs.created_at.isoformat() if obs.created_at else "",
    )


def get_observation_attachment(
    db: Optional[Session],
    trial_id: str,
    obs_id: str,
    *,
    tenant_id: str = "enterprise_default",
) -> Tuple[bytes, str]:
    if db is None:
        raise HTTPException(status_code=503, detail="Database unavailable.")
    trial = db.query(FieldTrial).filter(FieldTrial.id == trial_id, FieldTrial.tenant_id == tenant_id).first()
    if trial is None:
        raise HTTPException(status_code=404, detail="Field trial not found.")
    obs = db.query(FieldTrialObservation).filter(
        FieldTrialObservation.id == obs_id,
        FieldTrialObservation.trial_id == trial_id,
    ).first()
    if obs is None or not obs.attachment_path:
        raise HTTPException(status_code=404, detail="Attachment not found.")
    data = download_object_from_storage(obs.attachment_path)
    return data, (obs.attachment_name or "attachment")


def update_report_status(
    db: Optional[Session],
    *,
    trial_id: str,
    report_status: str,
    user_id: Optional[str],
    user_email: Optional[str],
    tenant_id: str = "enterprise_default",
) -> TrialDetailResponse:
    if db is None:
        raise HTTPException(status_code=503, detail="Database unavailable.")
    trial = db.query(FieldTrial).filter(FieldTrial.id == trial_id, FieldTrial.tenant_id == tenant_id).first()
    if trial is None:
        raise HTTPException(status_code=404, detail="Field trial not found.")
    trial.report_status = report_status
    if report_status == "approved":
        trial.status = "analyzed"
    db.commit()

    record_audit_event(
        db,
        action="field_trial.report_status_updated",
        resource_type="field_trial",
        resource_id=trial.id,
        user_id=user_id,
        user_email=user_email,
        details={"report_status": report_status},
    )
    return get_trial_detail(db, trial.id, tenant_id=tenant_id)


def generate_ai_evidence_summary(
    db: Optional[Session],
    *,
    trial_id: str,
    user_id: Optional[str],
    user_email: Optional[str],
    tenant_id: str = "enterprise_default",
) -> AiEvidenceResponse:
    detail = get_trial_detail(db, trial_id, tenant_id=tenant_id)

    if not is_ollama_active() and not is_qwen_cloud_active():
        return AiEvidenceResponse(
            trial_id=trial_id,
            ai_mode="unavailable",
            is_available=False,
            summary=(
                "Live AI Evidence Assistant is currently unavailable. "
                "Continue using the manual treatment analysis table, missing-data flags, and PDF draft report."
            ),
            disclaimer="Manual workflow active — no simulated AI summary generated.",
        )

    obs_lines = "\n".join(
        f"- [Obs {o.id[:8]} | {o.observation_date} | {o.plot_code or 'Unassigned'} ({o.treatment_name or '-'})] "
        f"Stage={o.crop_growth_stage or 'N/A'}, Severity={o.disease_severity_pct if o.disease_severity_pct is not None else 'N/A'}%, "
        f"Pest={o.pest_incidence_pct if o.pest_incidence_pct is not None else 'N/A'}%, "
        f"Yield={o.yield_kg_ha if o.yield_kg_ha is not None else 'N/A'} kg/ha, Notes={o.researcher_notes or '-'}"
        for o in detail.observations[:15]
    ) or "None recorded."

    calc_lines = "\n".join(
        f"- {c.group_name} ({c.group_type}): Obs={c.observation_count}, MeanSeverity={c.mean_disease_severity_pct}%, "
        f"MeanYield={c.mean_yield_kg_ha} kg/ha, AbbottEfficacy={c.abbotts_efficacy_pct}%, YieldGain={c.yield_gain_pct}%"
        for c in detail.analysis.comparisons
    ) or "No treatment comparisons available."

    flags = "\n".join(
        f"- {f}" for f in (detail.analysis.missing_data_flags + detail.analysis.incomparable_conditions)
    ) or "None."

    system_prompt = (
        "You are an agronomic field-trial evidence assistant.\n"
        "Strict Rules:\n"
        "1. Use ONLY the recorded observations and calculated metrics provided.\n"
        "2. NEVER invent measurements, scientific conclusions, or regulatory approvals.\n"
        "3. Cite [Obs ID | Date] for every observation.\n"
        "4. Output these exact four headings:\n"
        "Recorded Facts:\n"
        "Calculated Results:\n"
        "Missing Evidence & Inconsistencies:\n"
        "AI-Generated Interpretation:"
    )
    user_prompt = (
        f"Trial: {detail.trial_code} — {detail.title}\n"
        f"Crop: {detail.crop} | Product: {detail.product_name} ({detail.active_ingredient})\n\n"
        f"Observations:\n{obs_lines}\n\n"
        f"Calculated Comparisons:\n{calc_lines}\n\n"
        f"Data Completeness Flags:\n{flags}"
    )

    try:
        summary, mode = _call_active_llm(
            [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ]
        )
        record_audit_event(
            db,
            action="field_trial.ai_evidence_generated",
            resource_type="field_trial",
            resource_id=trial_id,
            user_id=user_id,
            user_email=user_email,
            details={"ai_mode": mode},
        )
        meta = get_active_provider_metadata()
        return AiEvidenceResponse(
            trial_id=trial_id,
            ai_mode=mode,
            ai_provider=meta["provider"],
            ai_model=meta["model"],
            is_available=True,
            summary=summary,
            disclaimer=f"Draft AI synthesis via {meta['provider']} ({meta['model']}) grounded in recorded observations. Requires researcher review.",
        )
    except Exception:
        return AiEvidenceResponse(
            trial_id=trial_id,
            ai_mode="unavailable",
            is_available=False,
            summary=(
                "Live AI Evidence Assistant timed out or could not be reached. "
                "Continue using the manual treatment analysis and PDF draft report."
            ),
            disclaimer="Manual workflow active — no simulated AI summary generated.",
        )
