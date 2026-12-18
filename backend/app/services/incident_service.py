import re
import uuid
from collections import Counter
from typing import List, Optional, Tuple
from fastapi import HTTPException
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.models.entities import IncidentCase, IncidentEvent
from app.schemas.incidents import (
    IncidentAiEvidenceResponse,
    IncidentCaseDetail,
    IncidentCaseSummary,
    IncidentEventOut,
    IncidentOverviewResponse,
    IncidentUpdateRequest,
    TrendCount,
)
from app.services.audit_service import record_audit_event
from app.services.incident_ai import classify_complaint_with_ai, detect_safety_flags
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

MAX_ATTACHMENT_BYTES = 10 * 1024 * 1024
ALLOWED_EXTENSIONS = (".png", ".jpg", ".jpeg", ".pdf", ".csv", ".txt")


def _ensure_demo_incidents_seed(db: Session, tenant_id: str = "enterprise_default") -> None:
    if db.query(IncidentCase).count() > 0:
        return

    cases = [
        IncidentCase(
            id="demo-inc-001",
            case_number="INC-2026-9041",
            severity="critical",
            category="adverse_event",
            summary="Applicator reported skin rash and eye irritation during tank mixing; spray drift near pond reported.",
            status="under_investigation",
            customer_name="Vale Verde Agropecuária (Synthetic)",
            customer_contact="stewardship-contact@example.invalid",
            product_name="Glufosinate-Ammonium 150 SL",
            batch_lot_number="LOT-BR-2602-A",
            crop="Soybean",
            region="LATAM South",
            incident_date="2026-04-02",
            description="Operator experienced skin rash and eye irritation after hose coupling leak during mixing. Small runoff reached farm pond.",
            safety_flags=["human_health", "environmental_safety"],
            urgent_review_required=True,
            escalated=True,
            ai_reasoning="Deterministic safety guardrail flagged human_health and environmental_safety keywords.",
            assigned_to="Dr. Elena Vance",
            tenant_id=tenant_id,
            is_demo_data=True,
            created_by="system_seed",
        ),
        IncidentCase(
            id="demo-inc-002",
            case_number="INC-2026-9042",
            severity="high",
            category="product_quality",
            summary="Nozzle crystallization and filter clogging reported across 3 sprayers from batch LOT-EU-2601-C.",
            status="open",
            customer_name="Nordic Grain Co-op (Synthetic)",
            customer_contact="ops@example.invalid",
            product_name="Azoxystrobin 250 SC",
            batch_lot_number="LOT-EU-2601-C",
            crop="Wheat",
            region="EU Central",
            incident_date="2026-04-05",
            description="Suspension settled into crystalline sediment in cold storage (4C), clogging 80-mesh sprayer nozzles.",
            safety_flags=[],
            urgent_review_required=False,
            escalated=False,
            ai_reasoning="Formulation stability / quality issue linked to cold-storage crystallization.",
            assigned_to="Marcus Thorne",
            tenant_id=tenant_id,
            is_demo_data=True,
            created_by="system_seed",
        ),
        IncidentCase(
            id="demo-inc-003",
            case_number="INC-2026-9038",
            severity="medium",
            category="product_performance",
            summary="Reduced stem borer knockdown observed on late-planted wheat; resolved as late application timing.",
            status="resolved",
            customer_name="Punjab Agri Inputs (Synthetic)",
            customer_contact="dealer@example.invalid",
            product_name="Chlorantraniliprole 200 SC",
            batch_lot_number="LOT-IN-2601-B",
            crop="Wheat",
            region="South Asia",
            incident_date="2026-03-18",
            description="Customer reported 55% control instead of expected >80%. Field visit confirmed application occurred 14 days past threshold.",
            safety_flags=[],
            urgent_review_required=False,
            escalated=False,
            ai_reasoning="Application timing variance outside label window.",
            assigned_to="Marcus Thorne",
            root_cause="Application performed at BBCH 45 instead of recommended BBCH 31-33.",
            capa_actions="Shared regional timing advisory bulletin with distributor.",
            resolution_details="Technical agronomist visit completed; batch retain sample passed QC.",
            customer_communication="Provided written agronomic guidance for next season.",
            tenant_id=tenant_id,
            is_demo_data=True,
            created_by="system_seed",
        ),
    ]
    db.add_all(cases)
    db.flush()

    events = [
        IncidentEvent(
            id="demo-ev-01",
            case_id="demo-inc-001",
            event_type="intake",
            note="Case registered and automatically escalated for urgent human stewardship review.",
            actor_email="system_seed",
        ),
        IncidentEvent(
            id="demo-ev-02",
            case_id="demo-inc-002",
            event_type="intake",
            note="Nozzle crystallization complaint logged; batch retain sample requested.",
            actor_email="system_seed",
        ),
        IncidentEvent(
            id="demo-ev-03",
            case_id="demo-inc-003",
            event_type="resolution",
            note="Case resolved after QC retain verification and field agronomy visit.",
            actor_email="analyst@agroai.io",
        ),
    ]
    db.add_all(events)
    db.commit()


def _to_summary(c: IncidentCase) -> IncidentCaseSummary:
    return IncidentCaseSummary(
        id=c.id,
        case_number=c.case_number,
        severity=c.severity,
        category=c.category,
        summary=c.summary,
        status=c.status,
        customer_name=c.customer_name,
        product_name=c.product_name,
        batch_lot_number=c.batch_lot_number,
        crop=c.crop,
        region=c.region,
        incident_date=c.incident_date,
        safety_flags=[str(x) for x in (c.safety_flags or [])],
        urgent_review_required=bool(c.urgent_review_required),
        escalated=bool(c.escalated),
        assigned_to=c.assigned_to,
        is_demo_data=bool(c.is_demo_data),
        created_at=c.created_at.isoformat() if c.created_at else "",
    )


def _count_by(items: List[IncidentCase], attr: str) -> List[TrendCount]:
    counts = Counter(getattr(i, attr) or "Unknown" for i in items)
    return [TrendCount(label=k, count=v) for k, v in counts.most_common()]


def get_incidents_overview(
    db: Optional[Session],
    *,
    search: Optional[str] = None,
    category: Optional[str] = None,
    severity: Optional[str] = None,
    status_filter: Optional[str] = None,
    tenant_id: str = "enterprise_default",
) -> IncidentOverviewResponse:
    if db is None:
        raise HTTPException(status_code=503, detail="PostgreSQL database unavailable.")
    _ensure_demo_incidents_seed(db, tenant_id=tenant_id)

    all_cases = db.query(IncidentCase).filter(IncidentCase.tenant_id == tenant_id).all()

    query = db.query(IncidentCase).filter(IncidentCase.tenant_id == tenant_id)
    if search and search.strip():
        term = f"%{search.strip()}%"
        query = query.filter(
            or_(
                IncidentCase.case_number.ilike(term),
                IncidentCase.summary.ilike(term),
                IncidentCase.product_name.ilike(term),
                IncidentCase.batch_lot_number.ilike(term),
                IncidentCase.customer_name.ilike(term),
            )
        )
    if category and category != "All":
        query = query.filter(IncidentCase.category == category)
    if severity and severity != "All":
        query = query.filter(IncidentCase.severity == severity)
    if status_filter and status_filter != "All":
        query = query.filter(IncidentCase.status == status_filter)

    filtered = query.order_by(IncidentCase.created_at.desc()).all()

    return IncidentOverviewResponse(
        total=len(filtered),
        open_count=sum(1 for c in all_cases if c.status not in ("resolved", "closed")),
        urgent_safety_count=sum(1 for c in all_cases if c.urgent_review_required),
        critical_high_count=sum(1 for c in all_cases if c.severity in ("critical", "high")),
        resolved_count=sum(1 for c in all_cases if c.status in ("resolved", "closed")),
        by_category=_count_by(all_cases, "category"),
        by_severity=_count_by(all_cases, "severity"),
        by_region=_count_by(all_cases, "region"),
        by_status=_count_by(all_cases, "status"),
        items=[_to_summary(c) for c in filtered],
    )


def register_complaint(
    db: Optional[Session],
    *,
    customer_name: str,
    customer_contact: Optional[str],
    product_name: str,
    batch_lot_number: Optional[str],
    crop: Optional[str],
    region: str,
    incident_date: str,
    description: str,
    category: Optional[str],
    run_ai_classification: bool,
    attachment_filename: Optional[str],
    attachment_content_type: Optional[str],
    attachment_bytes: Optional[bytes],
    user_id: Optional[str],
    user_email: Optional[str],
    tenant_id: str = "enterprise_default",
) -> IncidentCaseDetail:
    if db is None:
        raise HTTPException(status_code=503, detail="Database unavailable.")

    if not re.match(r"^\d{4}-\d{2}-\d{2}$", incident_date):
        raise HTTPException(status_code=400, detail="incident_date must be YYYY-MM-DD.")

    case_id = str(uuid.uuid4())
    case_number = f"INC-2026-{uuid.uuid4().hex[:5].upper()}"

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
        obj_path = f"incidents/{case_id}/{safe_name}"
        try:
            attachment_path = upload_object_to_storage(
                obj_path,
                attachment_bytes,
                content_type=attachment_content_type or "application/octet-stream",
            )
        except SupabaseStorageError as exc:
            raise HTTPException(status_code=500, detail=f"Attachment upload failed: {exc}")

    # Run AI Classification + deterministic safety guardrails
    if run_ai_classification:
        cls = classify_complaint_with_ai(
            description=description,
            product_name=product_name,
            batch_lot_number=batch_lot_number or "",
            crop=crop or "",
            region=region,
            incident_date=incident_date,
        )
        final_cat = category if (category and category != "auto") else cls.category
        final_sev = cls.suggested_severity
        final_summary = cls.summary or description[:220]
        safety_flags = cls.safety_flags
        urgent = cls.urgent_review_required
        ai_reasoning = cls.reasoning
        ai_cls_dict = cls.model_dump()
    else:
        safety_flags = detect_safety_flags(description)
        urgent = any(f in ("human_health", "animal_safety", "environmental_safety") for f in safety_flags)
        final_cat = category if (category and category != "auto") else "other"
        final_sev = "critical" if "human_health" in safety_flags else ("high" if urgent else "medium")
        final_summary = description[:220]
        ai_reasoning = "Manual classification; deterministic safety keyword check applied."
        ai_cls_dict = {"ai_mode": "manual"}

    case = IncidentCase(
        id=case_id,
        case_number=case_number,
        severity=final_sev,
        category=final_cat,
        summary=final_summary,
        status="open",
        customer_name=customer_name.strip(),
        customer_contact=customer_contact,
        product_name=product_name.strip(),
        batch_lot_number=batch_lot_number,
        crop=crop,
        region=region.strip(),
        incident_date=incident_date,
        description=description.strip(),
        ai_classification=ai_cls_dict,
        safety_flags=safety_flags,
        urgent_review_required=urgent,
        escalated=urgent,
        ai_reasoning=ai_reasoning,
        tenant_id=tenant_id,
        is_demo_data=False,
        created_by=user_email,
    )
    db.add(case)
    db.flush()

    db.add(
        IncidentEvent(
            id=str(uuid.uuid4()),
            case_id=case.id,
            event_type="intake",
            note=(
                f"Complaint registered ({final_cat}, severity={final_sev})."
                + (" Escalated for urgent safety review." if urgent else "")
            ),
            actor_email=user_email,
            attachment_path=attachment_path,
            attachment_name=safe_name,
        )
    )
    db.commit()

    record_audit_event(
        db,
        action="incident.registered",
        resource_type="incident_case",
        resource_id=case.id,
        user_id=user_id,
        user_email=user_email,
        details={"case_number": case.case_number, "severity": final_sev, "urgent": urgent},
    )
    return get_case_detail(db, case.id, tenant_id=tenant_id)


def get_case_detail(
    db: Optional[Session],
    case_id: str,
    *,
    tenant_id: str = "enterprise_default",
) -> IncidentCaseDetail:
    if db is None:
        raise HTTPException(status_code=503, detail="Database unavailable.")
    _ensure_demo_incidents_seed(db, tenant_id=tenant_id)

    case = db.query(IncidentCase).filter(IncidentCase.id == case_id, IncidentCase.tenant_id == tenant_id).first()
    if case is None:
        raise HTTPException(status_code=404, detail="Incident case not found.")

    events = (
        db.query(IncidentEvent)
        .filter(IncidentEvent.case_id == case.id)
        .order_by(IncidentEvent.created_at.desc())
        .all()
    )

    summary = _to_summary(case)
    return IncidentCaseDetail(
        **summary.model_dump(),
        customer_contact=case.customer_contact,
        description=case.description,
        ai_classification=case.ai_classification or {},
        ai_reasoning=case.ai_reasoning,
        root_cause=case.root_cause,
        capa_actions=case.capa_actions,
        resolution_details=case.resolution_details,
        customer_communication=case.customer_communication,
        events=[
            IncidentEventOut(
                id=e.id,
                case_id=e.case_id,
                event_type=e.event_type,
                note=e.note,
                actor_email=e.actor_email,
                attachment_name=e.attachment_name,
                has_attachment=bool(e.attachment_path),
                created_at=e.created_at.isoformat() if e.created_at else "",
            )
            for e in events
        ],
    )


def update_case(
    db: Optional[Session],
    *,
    case_id: str,
    payload: IncidentUpdateRequest,
    user_id: Optional[str],
    user_email: Optional[str],
    tenant_id: str = "enterprise_default",
) -> IncidentCaseDetail:
    if db is None:
        raise HTTPException(status_code=503, detail="Database unavailable.")
    case = db.query(IncidentCase).filter(IncidentCase.id == case_id, IncidentCase.tenant_id == tenant_id).first()
    if case is None:
        raise HTTPException(status_code=404, detail="Incident case not found.")

    changes: List[str] = []
    if payload.status is not None and payload.status != case.status:
        changes.append(f"Status: {case.status} -> {payload.status}")
        case.status = payload.status
    if payload.severity is not None and payload.severity != case.severity:
        changes.append(f"Severity: {case.severity} -> {payload.severity}")
        case.severity = payload.severity
    if payload.assigned_to is not None and payload.assigned_to != case.assigned_to:
        changes.append(f"Assigned to: {payload.assigned_to}")
        case.assigned_to = payload.assigned_to
    if payload.escalated is not None and payload.escalated != case.escalated:
        changes.append(f"Escalated: {payload.escalated}")
        case.escalated = payload.escalated
    if payload.root_cause is not None:
        case.root_cause = payload.root_cause
    if payload.capa_actions is not None:
        case.capa_actions = payload.capa_actions
    if payload.resolution_details is not None:
        case.resolution_details = payload.resolution_details
    if payload.customer_communication is not None:
        case.customer_communication = payload.customer_communication

    if changes or payload.resolution_details:
        ev_type = "resolution" if payload.status in ("resolved", "closed") else "status_change"
        note = "; ".join(changes) if changes else "Updated investigation / resolution details."
        db.add(
            IncidentEvent(
                id=str(uuid.uuid4()),
                case_id=case.id,
                event_type=ev_type,
                note=note,
                actor_email=user_email,
            )
        )

    db.commit()
    record_audit_event(
        db,
        action="incident.updated",
        resource_type="incident_case",
        resource_id=case.id,
        user_id=user_id,
        user_email=user_email,
        details={"changes": changes, "status": case.status},
    )
    return get_case_detail(db, case.id, tenant_id=tenant_id)


def add_case_event(
    db: Optional[Session],
    *,
    case_id: str,
    note: str,
    event_type: str,
    attachment_filename: Optional[str],
    attachment_content_type: Optional[str],
    attachment_bytes: Optional[bytes],
    user_id: Optional[str],
    user_email: Optional[str],
    tenant_id: str = "enterprise_default",
) -> IncidentEventOut:
    if db is None:
        raise HTTPException(status_code=503, detail="Database unavailable.")
    case = db.query(IncidentCase).filter(IncidentCase.id == case_id, IncidentCase.tenant_id == tenant_id).first()
    if case is None:
        raise HTTPException(status_code=404, detail="Incident case not found.")

    attachment_path: Optional[str] = None
    safe_name: Optional[str] = None
    if attachment_bytes is not None and attachment_filename:
        if len(attachment_bytes) > MAX_ATTACHMENT_BYTES:
            raise HTTPException(status_code=400, detail="Attachment exceeds 10 MB limit.")
        if not attachment_filename.lower().endswith(ALLOWED_EXTENSIONS):
            raise HTTPException(status_code=400, detail="Unsupported attachment type.")
        safe_name = re.sub(r"[^a-zA-Z0-9._\-]", "_", attachment_filename)
        obj_path = f"incidents/{case.id}/{uuid.uuid4().hex[:8]}_{safe_name}"
        attachment_path = upload_object_to_storage(
            obj_path,
            attachment_bytes,
            content_type=attachment_content_type or "application/octet-stream",
        )

    ev = IncidentEvent(
        id=str(uuid.uuid4()),
        case_id=case.id,
        event_type=event_type,
        note=note.strip(),
        actor_email=user_email,
        attachment_path=attachment_path,
        attachment_name=safe_name,
    )
    db.add(ev)
    db.commit()
    db.refresh(ev)

    record_audit_event(
        db,
        action="incident.event_added",
        resource_type="incident_event",
        resource_id=ev.id,
        user_id=user_id,
        user_email=user_email,
        details={"case_id": case.id, "event_type": event_type},
    )

    return IncidentEventOut(
        id=ev.id,
        case_id=ev.case_id,
        event_type=ev.event_type,
        note=ev.note,
        actor_email=ev.actor_email,
        attachment_name=ev.attachment_name,
        has_attachment=bool(ev.attachment_path),
        created_at=ev.created_at.isoformat() if ev.created_at else "",
    )


def get_event_attachment(
    db: Optional[Session],
    case_id: str,
    event_id: str,
    *,
    tenant_id: str = "enterprise_default",
) -> Tuple[bytes, str]:
    if db is None:
        raise HTTPException(status_code=503, detail="Database unavailable.")
    case = db.query(IncidentCase).filter(IncidentCase.id == case_id, IncidentCase.tenant_id == tenant_id).first()
    if case is None:
        raise HTTPException(status_code=404, detail="Incident case not found.")
    ev = db.query(IncidentEvent).filter(IncidentEvent.id == event_id, IncidentEvent.case_id == case_id).first()
    if ev is None or not ev.attachment_path:
        raise HTTPException(status_code=404, detail="Attachment not found.")
    return download_object_from_storage(ev.attachment_path), (ev.attachment_name or "attachment")


def generate_incident_ai_evidence(
    db: Optional[Session],
    *,
    case_id: str,
    user_id: Optional[str],
    user_email: Optional[str],
    tenant_id: str = "enterprise_default",
) -> IncidentAiEvidenceResponse:
    detail = get_case_detail(db, case_id, tenant_id=tenant_id)
    assert db is not None

    # Find recurring patterns by product or batch lot
    related = (
        db.query(IncidentCase)
        .filter(
            IncidentCase.tenant_id == tenant_id,
            IncidentCase.id != case_id,
            or_(
                IncidentCase.product_name == detail.product_name,
                IncidentCase.category == detail.category,
            ),
        )
        .all()
    )
    patterns = [
        f"{r.case_number} ({r.product_name or '-'} / {r.category} / {r.severity}): {r.summary[:100]}"
        for r in related[:5]
    ]

    if not is_ollama_active() and not is_qwen_cloud_active():
        return IncidentAiEvidenceResponse(
            case_id=case_id,
            ai_mode="unavailable",
            is_available=False,
            summary="Live AI Evidence Assistant is unavailable. Continue manual investigation and CAPA documentation.",
            recurring_patterns=patterns,
            disclaimer="Manual workflow active — no simulated AI summary generated.",
        )

    timeline = "\n".join(
        f"- [{e.created_at[:10]} | {e.event_type}] {e.note}" for e in detail.events[:12]
    ) or "None."
    related_txt = "\n".join(f"- {p}" for p in patterns) or "No related historical cases found."

    system_prompt = (
        "You are an agrochemical stewardship & incident investigation assistant.\n"
        "Strict Rules:\n"
        "1. Use ONLY recorded facts from the case and timeline.\n"
        "2. NEVER invent customer statements, root causes, or medical/safety clearances.\n"
        "3. Output these exact three headings:\n"
        "Recorded Facts:\n"
        "AI Interpretation:\n"
        "Missing Evidence:"
    )
    user_prompt = (
        f"Case: {detail.case_number} | Product: {detail.product_name} | Batch: {detail.batch_lot_number}\n"
        f"Severity: {detail.severity} | Safety Flags: {', '.join(detail.safety_flags) or 'None'}\n"
        f"Description: {detail.description or detail.summary}\n"
        f"Root Cause: {detail.root_cause or 'Not yet determined'}\n"
        f"Timeline:\n{timeline}\n\nRelated Cases:\n{related_txt}"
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
            action="incident.ai_evidence_generated",
            resource_type="incident_case",
            resource_id=case_id,
            user_id=user_id,
            user_email=user_email,
            details={"ai_mode": mode},
        )
        meta = get_active_provider_metadata()
        return IncidentAiEvidenceResponse(
            case_id=case_id,
            ai_mode=mode,
            ai_provider=meta["provider"],
            ai_model=meta["model"],
            is_available=True,
            summary=summary,
            recurring_patterns=patterns,
            disclaimer=f"AI-assisted synthesis via {meta['provider']} ({meta['model']}) grounded in recorded case data. Human stewardship review required.",
        )
    except Exception:
        return IncidentAiEvidenceResponse(
            case_id=case_id,
            ai_mode="unavailable",
            is_available=False,
            summary="Live AI Evidence Assistant timed out or could not be reached. Continue manual investigation.",
            recurring_patterns=patterns,
            disclaimer="Manual workflow active — no simulated AI summary generated.",
        )
