import re
import uuid
from typing import List, Optional
from fastapi import HTTPException, status
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.models.entities import RegulatoryDocument, RegulatoryDocumentPage
from app.schemas.regulatory import (
    ActiveIngredientItem,
    CitationItem,
    CompareResponse,
    FieldConflict,
    RegulatoryDocumentDetail,
    RegulatoryDocumentSummary,
    RegulatoryLibraryResponse,
    RegulatoryQAResponse,
)
from app.services.audit_service import record_audit_event
from app.services.pdf_parser import PdfValidationError, extract_pages_from_pdf, validate_pdf_bytes
from app.services.qwen_client import (
    REGULATORY_GLOSSARY,
    answer_regulatory_question,
    check_ai_health,
    extract_regulatory_fields,
    get_active_provider_metadata,
)
from app.services.storage_service import (
    SupabaseStorageError,
    download_pdf_from_storage,
    upload_pdf_to_storage,
)


def _ensure_demo_seed(db: Session) -> None:
    """Seed realistic synthetic demo dossiers if regulatory_documents is empty."""
    if db.query(RegulatoryDocument).count() > 0:
        return

    demos = [
        {
            "id": "demo-reg-001",
            "title": "Azoxystrobin 250 SC — EU Annex III Label (Demo)",
            "doc_type": "EPA_Label",
            "jurisdiction": "EU / EFSA",
            "status": "processed",
            "file_name": "azoxystrobin-250sc-eu-demo.pdf",
            "page_count": 3,
            "product_name": "Azoxystrobin 250 SC",
            "active_ingredients": [{"name": "Azoxystrobin", "concentration": "250 g/L (22.9% w/w)"}],
            "formulation": "SC (Suspension Concentrate)",
            "mrl": "0.5 mg/kg (Wheat grain) · 2.0 mg/kg (Tomato)",
            "phi": "14 days (Cereals) · 3 days (Fruiting vegetables)",
            "hazard_statements": [
                "H410: Very toxic to aquatic life with long lasting effects",
                "H332: Harmful if inhaled",
            ],
            "safety_precautions": [
                "P273: Avoid release to the environment",
                "P280: Wear protective gloves and respiratory protection",
                "SPe 3: Respect 15m buffer zone to surface water bodies",
            ],
            "regulatory_refs": ["EU Reg. 1107/2009", "EFSA MRL Review 2024/118"],
            "extraction_mode": "demo_mode",
            "uploaded_by": "admin@agroai.io",
            "pages": [
                (1, "Product Name: Azoxystrobin 250 SC. Formulation: SC (Suspension Concentrate). Active Ingredient: Azoxystrobin 250 g/L (22.9% w/w). Registration: EU Reg. 1107/2009."),
                (2, "Maximum Residue Limit (MRL): 0.5 mg/kg for wheat grain; 2.0 mg/kg for tomato per EFSA MRL Review 2024/118. Pre-Harvest Interval (PHI): 14 days for cereals, 3 days for fruiting vegetables."),
                (3, "Hazard Statements: H410 Very toxic to aquatic life with long lasting effects; H332 Harmful if inhaled. Precautions: P273, P280, SPe 3 15m aquatic buffer zone."),
            ],
        },
        {
            "id": "demo-reg-002",
            "title": "Azoxystrobin 250 SC — US EPA Master Label (Demo)",
            "doc_type": "EPA_Label",
            "jurisdiction": "United States (EPA)",
            "status": "processed",
            "file_name": "azoxystrobin-250sc-epa-demo.pdf",
            "page_count": 3,
            "product_name": "Azoxystrobin 250 SC",
            "active_ingredients": [{"name": "Azoxystrobin", "concentration": "250 g/L (22.9% w/w)"}],
            "formulation": "SC (Suspension Concentrate)",
            "mrl": "0.2 mg/kg (Wheat grain tolerance) · 1.5 mg/kg (Tomato)",
            "phi": "21 days (Wheat) · 0 days (Tomato)",
            "hazard_statements": [
                "H410: Very toxic to aquatic life with long lasting effects",
                "Signal Word: CAUTION — Harmful if absorbed through skin",
            ],
            "safety_precautions": [
                "P273: Do not apply directly to water",
                "P280: Long-sleeved shirt, waterproof gloves, shoes plus socks",
            ],
            "regulatory_refs": ["EPA Reg. No. 100-1098", "40 CFR 180.507"],
            "extraction_mode": "demo_mode",
            "uploaded_by": "analyst@agroai.io",
            "pages": [
                (1, "Product Name: Azoxystrobin 250 SC. EPA Reg. No. 100-1098. Active Ingredient: Azoxystrobin 250 g/L (22.9% w/w). Formulation: SC."),
                (2, "US Tolerance / MRL under 40 CFR 180.507: 0.2 mg/kg wheat grain; 1.5 mg/kg tomato. Pre-Harvest Interval (PHI): 21 days for wheat; 0 days for tomato."),
                (3, "Environmental Hazards: Toxic to freshwater and estuarine/marine fish. Do not apply directly to water. PPE: Long-sleeved shirt and waterproof gloves."),
            ],
        },
        {
            "id": "demo-reg-003",
            "title": "Glufosinate-Ammonium 150 SL — Safety Data Sheet (Demo)",
            "doc_type": "SDS",
            "jurisdiction": "Brazil (MAPA / ANVISA)",
            "status": "processed",
            "file_name": "glufosinate-150sl-sds-demo.pdf",
            "page_count": 2,
            "product_name": "Glufosinate-Ammonium 150 SL",
            "active_ingredients": [{"name": "Glufosinate-ammonium", "concentration": "150 g/L (13.5% w/w)"}],
            "formulation": "SL (Soluble Concentrate)",
            "mrl": "0.1 mg/kg (Soybean) · 0.05 mg/kg (Corn)",
            "phi": "7 days (Desiccation) · 60 days (Post-emergence)",
            "hazard_statements": [
                "H360Fd: May damage fertility. Suspected of damaging the unborn child",
                "H302: Harmful if swallowed",
                "H373: May cause damage to organs through prolonged exposure",
            ],
            "safety_precautions": [
                "P201: Obtain special instructions before use",
                "P280: Wear chemical-resistant gloves and face shield",
                "P308+P313: If exposed or concerned, get medical advice",
            ],
            "regulatory_refs": ["MAPA Reg. No. 08419", "ABNT NBR 14725"],
            "extraction_mode": "demo_mode",
            "uploaded_by": "admin@agroai.io",
            "pages": [
                (1, "SDS: Glufosinate-Ammonium 150 SL. MAPA Reg. No. 08419. Active Ingredient: Glufosinate-ammonium 150 g/L. GHS Classification: H360Fd, H302, H373."),
                (2, "Precautionary Statements: P201, P280, P308+P313. MRL: 0.1 mg/kg Soybean. PHI: 7 days pre-harvest desiccation."),
            ],
        },
    ]

    for item in demos:
        pages = item.pop("pages")
        doc = RegulatoryDocument(**item)
        db.add(doc)
        db.flush()
        for page_num, content in pages:
            db.add(
                RegulatoryDocumentPage(
                    document_id=doc.id,
                    page_number=page_num,
                    content=content,
                )
            )
    db.commit()


def _to_summary(doc: RegulatoryDocument) -> RegulatoryDocumentSummary:
    ais = [
        ActiveIngredientItem(
            name=str(ai.get("name", "")),
            concentration=str(ai.get("concentration", "")),
        )
        for ai in (doc.active_ingredients or [])
        if isinstance(ai, dict)
    ]
    return RegulatoryDocumentSummary(
        id=doc.id,
        title=doc.title,
        doc_type=doc.doc_type,
        jurisdiction=doc.jurisdiction,
        status=doc.status,
        file_name=doc.file_name,
        file_size_bytes=doc.file_size_bytes,
        page_count=doc.page_count or 0,
        product_name=doc.product_name,
        active_ingredients=ais,
        formulation=doc.formulation,
        mrl=doc.mrl,
        phi=doc.phi,
        extraction_mode=doc.extraction_mode or "demo_mode",
        uploaded_by=doc.uploaded_by,
        created_at=doc.created_at.isoformat() if doc.created_at else "",
    )


def _to_detail(doc: RegulatoryDocument) -> RegulatoryDocumentDetail:
    summary = _to_summary(doc)
    return RegulatoryDocumentDetail(
        **summary.model_dump(),
        storage_path=doc.storage_path,
        hazard_statements=[str(x) for x in (doc.hazard_statements or [])],
        safety_precautions=[str(x) for x in (doc.safety_precautions or [])],
        regulatory_refs=[str(x) for x in (doc.regulatory_refs or [])],
        error_message=doc.error_message,
        has_pdf_in_storage=bool(doc.storage_path),
    )


def list_documents(
    db: Optional[Session],
    *,
    search: Optional[str] = None,
    doc_type: Optional[str] = None,
    jurisdiction: Optional[str] = None,
) -> RegulatoryLibraryResponse:
    if db is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="PostgreSQL database is required for Regulatory Library.",
        )

    _ensure_demo_seed(db)
    query = db.query(RegulatoryDocument)

    if search and search.strip():
        term = f"%{search.strip()}%"
        query = query.filter(
            or_(
                RegulatoryDocument.title.ilike(term),
                RegulatoryDocument.product_name.ilike(term),
                RegulatoryDocument.jurisdiction.ilike(term),
                RegulatoryDocument.formulation.ilike(term),
            )
        )
    if doc_type and doc_type != "All":
        query = query.filter(RegulatoryDocument.doc_type == doc_type)
    if jurisdiction and jurisdiction != "All":
        query = query.filter(RegulatoryDocument.jurisdiction.ilike(f"%{jurisdiction}%"))

    docs = query.order_by(RegulatoryDocument.created_at.desc()).all()
    ai_health = check_ai_health()
    return RegulatoryLibraryResponse(
        total=len(docs),
        ai_mode=ai_health.get("status", "demo_mode"),
        is_demo_mode=not bool(ai_health.get("connected")),
        items=[_to_summary(d) for d in docs],
    )


def get_document_detail(
    db: Optional[Session],
    doc_id: str,
    user_email: Optional[str] = None,
    user_id: Optional[str] = None,
) -> RegulatoryDocumentDetail:
    if db is None:
        raise HTTPException(status_code=503, detail="Database unavailable.")
    _ensure_demo_seed(db)
    doc = db.query(RegulatoryDocument).filter(RegulatoryDocument.id == doc_id).first()
    if doc is None:
        raise HTTPException(status_code=404, detail="Regulatory document not found.")

    record_audit_event(
        db,
        action="regulatory.document_viewed",
        resource_type="regulatory_document",
        resource_id=doc.id,
        user_id=user_id,
        user_email=user_email,
    )
    return _to_detail(doc)


def upload_and_process_document(
    db: Optional[Session],
    *,
    filename: str,
    content_type: Optional[str],
    file_bytes: bytes,
    title: str,
    doc_type: str,
    jurisdiction: str,
    user_id: Optional[str],
    user_email: Optional[str],
    ip_address: Optional[str] = None,
) -> RegulatoryDocumentDetail:
    if db is None:
        raise HTTPException(status_code=503, detail="Database unavailable.")

    try:
        validate_pdf_bytes(filename, content_type, file_bytes)
    except PdfValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    doc_id = str(uuid.uuid4())
    safe_name = re.sub(r"[^a-zA-Z0-9._\-]", "_", filename)
    object_path = f"regulatory/{doc_id}/{safe_name}"

    doc = RegulatoryDocument(
        id=doc_id,
        title=title.strip() or safe_name,
        doc_type=doc_type,
        jurisdiction=jurisdiction.strip() or "Global",
        status="processing",
        file_name=safe_name,
        file_size_bytes=len(file_bytes),
        uploaded_by=user_email,
    )
    db.add(doc)
    db.commit()

    try:
        # 1. Upload to private Supabase Storage bucket
        upload_pdf_to_storage(object_path, file_bytes)
        doc.storage_path = object_path

        # 2. Extract text per page
        pages = extract_pages_from_pdf(file_bytes)
        doc.page_count = len(pages)

        for page_num, content in pages:
            db.add(
                RegulatoryDocumentPage(
                    document_id=doc.id,
                    page_number=page_num,
                    content=content or "(No selectable text on this page)",
                )
            )

        # 3. Extract structured regulatory fields (Live Qwen or Demo Mode)
        extracted = extract_regulatory_fields(doc.title, doc.jurisdiction, pages)
        doc.product_name = extracted.get("product_name")
        doc.active_ingredients = extracted.get("active_ingredients", [])
        doc.formulation = extracted.get("formulation")
        doc.mrl = extracted.get("mrl")
        doc.phi = extracted.get("phi")
        doc.hazard_statements = extracted.get("hazard_statements", [])
        doc.safety_precautions = extracted.get("safety_precautions", [])
        doc.regulatory_refs = extracted.get("regulatory_refs", [])
        doc.extraction_mode = extracted.get("extraction_mode", "demo_mode")
        doc.status = "processed"
        db.commit()
        db.refresh(doc)

        record_audit_event(
            db,
            action="regulatory.document_uploaded",
            resource_type="regulatory_document",
            resource_id=doc.id,
            user_id=user_id,
            user_email=user_email,
            details={
                "file_name": safe_name,
                "page_count": doc.page_count,
                "extraction_mode": doc.extraction_mode,
            },
            ip_address=ip_address,
        )
        return _to_detail(doc)

    except (SupabaseStorageError, PdfValidationError, Exception) as exc:
        doc.status = "failed"
        doc.error_message = str(exc)
        db.commit()
        record_audit_event(
            db,
            action="regulatory.document_upload_failed",
            resource_type="regulatory_document",
            resource_id=doc.id,
            user_id=user_id,
            user_email=user_email,
            details={"error": str(exc)},
            ip_address=ip_address,
        )
        raise HTTPException(status_code=500, detail=f"Document processing failed: {exc}")


def get_document_pdf_bytes(
    db: Optional[Session],
    doc_id: str,
    user_id: Optional[str],
    user_email: Optional[str],
) -> tuple[bytes, str]:
    if db is None:
        raise HTTPException(status_code=503, detail="Database unavailable.")
    doc = db.query(RegulatoryDocument).filter(RegulatoryDocument.id == doc_id).first()
    if doc is None:
        raise HTTPException(status_code=404, detail="Document not found.")
    if not doc.storage_path:
        raise HTTPException(
            status_code=404,
            detail="No PDF file is stored in Supabase Storage for this demonstration record.",
        )

    pdf_bytes = download_pdf_from_storage(doc.storage_path)
    record_audit_event(
        db,
        action="regulatory.document_pdf_accessed",
        resource_type="regulatory_document",
        resource_id=doc.id,
        user_id=user_id,
        user_email=user_email,
    )
    return pdf_bytes, (doc.file_name or f"{doc.id}.pdf")


def ask_regulatory_question(
    db: Optional[Session],
    *,
    question: str,
    document_id: Optional[str],
    user_id: Optional[str],
    user_email: Optional[str],
) -> RegulatoryQAResponse:
    if db is None:
        raise HTTPException(status_code=503, detail="Database unavailable.")
    _ensure_demo_seed(db)

    page_query = db.query(RegulatoryDocumentPage, RegulatoryDocument).join(
        RegulatoryDocument,
        RegulatoryDocumentPage.document_id == RegulatoryDocument.id,
    )
    if document_id:
        page_query = page_query.filter(RegulatoryDocument.id == document_id)

    rows = page_query.all()
    raw_tokens = [t.lower() for t in re.findall(r"[a-zA-Z0-9]{2,}", question)]
    expanded_tokens = list(raw_tokens)
    for tok in raw_tokens:
        expansion = REGULATORY_GLOSSARY.get(tok.upper())
        if expansion:
            expanded_tokens.extend(re.findall(r"[a-zA-Z0-9]{3,}", expansion.lower()))
    tokens = list(dict.fromkeys(expanded_tokens))

    scored = []
    for page, doc in rows:
        text_lower = page.content.lower()
        score = sum(text_lower.count(tok) for tok in tokens) if tokens else 1
        if score > 0 or document_id:
            scored.append((score, page, doc))

    scored.sort(key=lambda x: x[0], reverse=True)
    top_matches = scored[:4]

    matched_snippets = [
        {
            "document_id": doc.id,
            "document_title": doc.title,
            "page_number": page.page_number,
            "snippet": page.content[:800],
        }
        for _, page, doc in top_matches
    ]

    answer, ai_mode = answer_regulatory_question(question, matched_snippets)
    is_demo = ai_mode == "demo_mode"
    meta = get_active_provider_metadata()

    record_audit_event(
        db,
        action="regulatory.qa_queried",
        resource_type="regulatory_document",
        resource_id=document_id or "library",
        user_id=user_id,
        user_email=user_email,
        details={"ai_mode": ai_mode, "citation_count": len(matched_snippets)},
    )

    return RegulatoryQAResponse(
        question=question,
        answer=answer,
        ai_mode=ai_mode,
        ai_provider=meta["provider"] if not is_demo else "demo",
        ai_model=meta["model"] if not is_demo else "heuristic-fallback",
        is_demo_mode=is_demo,
        disclaimer=(
            "DEMO MODE: Synthesized from indexed page text without live LLM inference. Do not treat as validated regulatory advice."
            if is_demo
            else f"Generated via {meta['provider']} ({meta['model']}) grounded in indexed document pages. Verify against official source dossiers."
        ),
        citations=[CitationItem(**item) for item in matched_snippets],
    )


def compare_documents(
    db: Optional[Session],
    *,
    document_ids: List[str],
    user_id: Optional[str],
    user_email: Optional[str],
) -> CompareResponse:
    if db is None:
        raise HTTPException(status_code=503, detail="Database unavailable.")
    _ensure_demo_seed(db)

    docs = (
        db.query(RegulatoryDocument)
        .filter(RegulatoryDocument.id.in_(document_ids))
        .all()
    )
    if len(docs) < 2:
        raise HTTPException(
            status_code=400,
            detail="Select at least two valid regulatory documents to compare.",
        )

    details = [_to_detail(d) for d in docs]

    def norm_ai(d: RegulatoryDocumentDetail) -> str:
        return ", ".join(f"{a.name} ({a.concentration})" for a in d.active_ingredients) or "—"

    fields_spec = [
        ("product_name", "Product Name", lambda d: d.product_name or "—"),
        ("active_ingredients", "Active Ingredients", norm_ai),
        ("formulation", "Formulation", lambda d: d.formulation or "—"),
        ("mrl", "Maximum Residue Limit (MRL)", lambda d: d.mrl or "—"),
        ("phi", "Pre-Harvest Interval (PHI)", lambda d: d.phi or "—"),
        ("hazard_statements", "Hazard Statements", lambda d: "; ".join(d.hazard_statements) or "—"),
        ("regulatory_refs", "Regulatory References", lambda d: "; ".join(d.regulatory_refs) or "—"),
    ]

    comparisons: List[FieldConflict] = []
    conflict_count = 0

    for key, label, extractor in fields_spec:
        values_by_doc = {d.id: extractor(d) for d in details}
        unique_vals = {v.strip().lower() for v in values_by_doc.values() if v.strip() and v.strip() != "—"}
        has_conflict = len(unique_vals) > 1
        if has_conflict:
            conflict_count += 1
        comparisons.append(
            FieldConflict(
                field=key,
                label=label,
                has_conflict=has_conflict,
                values_by_doc=values_by_doc,
                note=(
                    "Divergent values detected across selected documents."
                    if has_conflict
                    else "Consistent across selected documents."
                ),
            )
        )

    record_audit_event(
        db,
        action="regulatory.documents_compared",
        resource_type="regulatory_document",
        resource_id=",".join(document_ids),
        user_id=user_id,
        user_email=user_email,
        details={"conflict_count": conflict_count},
    )

    return CompareResponse(
        documents=details,
        comparisons=comparisons,
        conflict_count=conflict_count,
    )
