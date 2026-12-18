import uuid
from datetime import datetime, timezone
from sqlalchemy import Boolean, Column, DateTime, Integer, Numeric, String, Text
from sqlalchemy.dialects.postgresql import JSONB

from app.core.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    email = Column(String(255), unique=True, nullable=False, index=True)
    full_name = Column(String(150), nullable=False)
    hashed_password = Column(String(255), nullable=False)
    role = Column(String(32), nullable=False, default="analyst")  # admin | analyst | viewer
    department = Column(String(100), nullable=True)
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(36), nullable=True, index=True)
    user_email = Column(String(255), nullable=True)
    action = Column(String(100), nullable=False, index=True)
    resource_type = Column(String(64), nullable=False)
    resource_id = Column(String(64), nullable=True)
    details = Column(JSONB, nullable=True)
    ip_address = Column(String(64), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, index=True)


class ProductRecord(Base):
    __tablename__ = "product_records"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    sku_code = Column(String(64), unique=True, nullable=False, index=True)
    name = Column(String(200), nullable=False)
    category = Column(String(80), nullable=False)  # Herbicide | Fungicide | Insecticide | Biostimulant
    active_ingredient = Column(String(200), nullable=False)
    registration_status = Column(String(40), nullable=False, default="active")
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)


class RegulatoryDocument(Base):
    __tablename__ = "regulatory_documents"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    title = Column(String(255), nullable=False)
    doc_type = Column(String(64), nullable=False)  # SDS | EPA_Label | MRL_Notice | Registration
    jurisdiction = Column(String(64), nullable=False)
    storage_path = Column(String(500), nullable=True)
    status = Column(String(40), nullable=False, default="processed")  # uploading | processing | processed | failed
    file_name = Column(String(255), nullable=True)
    file_size_bytes = Column(Integer, nullable=True)
    page_count = Column(Integer, nullable=True, default=0)
    product_name = Column(String(200), nullable=True, index=True)
    active_ingredients = Column(JSONB, nullable=True, default=list)
    formulation = Column(String(120), nullable=True)
    mrl = Column(String(200), nullable=True)
    phi = Column(String(120), nullable=True)
    hazard_statements = Column(JSONB, nullable=True, default=list)
    safety_precautions = Column(JSONB, nullable=True, default=list)
    regulatory_refs = Column(JSONB, nullable=True, default=list)
    extraction_mode = Column(String(32), nullable=False, default="demo_mode")  # live_qwen | demo_mode
    error_message = Column(Text, nullable=True)
    uploaded_by = Column(String(255), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)


class RegulatoryDocumentPage(Base):
    __tablename__ = "regulatory_document_pages"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    document_id = Column(String(36), nullable=False, index=True)
    page_number = Column(Integer, nullable=False)
    content = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)


class HistoricalSalesRecord(Base):
    __tablename__ = "historical_sales_records"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    product_sku = Column(String(64), nullable=False, index=True)
    product_name = Column(String(200), nullable=False)
    crop = Column(String(100), nullable=False)
    region = Column(String(80), nullable=False, index=True)
    season = Column(String(40), nullable=False)
    period_month = Column(String(7), nullable=False, index=True)  # YYYY-MM
    actual_volume_mt = Column(Numeric(12, 2), nullable=False)
    current_inventory_mt = Column(Numeric(12, 2), nullable=False, default=0)
    lead_time_days = Column(Integer, nullable=False, default=21)
    is_demo_data = Column(Boolean, nullable=False, default=True)
    uploaded_by = Column(String(255), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)


class DemandForecast(Base):
    __tablename__ = "demand_forecasts"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    product_sku = Column(String(64), nullable=False, index=True)
    product_name = Column(String(200), nullable=True)
    crop = Column(String(100), nullable=True)
    region = Column(String(80), nullable=False)
    season = Column(String(40), nullable=False)
    forecast_month = Column(String(7), nullable=True, index=True)
    predicted_volume_mt = Column(Numeric(12, 2), nullable=False)
    lower_bound_mt = Column(Numeric(12, 2), nullable=True)
    upper_bound_mt = Column(Numeric(12, 2), nullable=True)
    recommended_stock_mt = Column(Numeric(12, 2), nullable=True)
    current_inventory_mt = Column(Numeric(12, 2), nullable=True, default=0)
    risk_status = Column(String(32), nullable=True, default="optimal")  # stockout_risk | optimal | excess_inventory
    confidence_score = Column(Numeric(5, 2), nullable=True)
    method = Column(String(64), nullable=True, default="seasonal_holt_winters")
    is_demo_data = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)


class FieldTrial(Base):
    __tablename__ = "field_trials"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    trial_code = Column(String(64), unique=True, nullable=False, index=True)
    title = Column(String(255), nullable=True)
    crop = Column(String(100), nullable=False)
    region = Column(String(100), nullable=False)
    location = Column(String(150), nullable=True)
    product_name = Column(String(200), nullable=True)
    active_ingredient = Column(String(200), nullable=True)
    methodology = Column(Text, nullable=True)
    start_date = Column(String(10), nullable=True)
    end_date = Column(String(10), nullable=True)
    responsible_researcher = Column(String(150), nullable=True)
    efficacy_pct = Column(Numeric(5, 2), nullable=True)
    status = Column(String(40), nullable=False, default="active")
    report_status = Column(String(32), nullable=False, default="draft")  # draft | reviewed | approved
    tenant_id = Column(String(64), nullable=False, default="enterprise_default")
    is_demo_data = Column(Boolean, nullable=False, default=True)
    created_by = Column(String(255), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)


class FieldTrialPlot(Base):
    __tablename__ = "field_trial_plots"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    trial_id = Column(String(36), nullable=False, index=True)
    plot_code = Column(String(64), nullable=False)
    group_type = Column(String(32), nullable=False)  # control | treatment
    treatment_name = Column(String(200), nullable=False)
    dosage = Column(String(120), nullable=True)
    replicate_number = Column(Integer, nullable=False, default=1)
    plot_area_sqm = Column(Numeric(10, 2), nullable=True)
    soil_type = Column(String(100), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)


class FieldTrialObservation(Base):
    __tablename__ = "field_trial_observations"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    trial_id = Column(String(36), nullable=False, index=True)
    plot_id = Column(String(36), nullable=True, index=True)
    observation_date = Column(String(10), nullable=False)
    crop_growth_stage = Column(String(120), nullable=True)
    pest_incidence_pct = Column(Numeric(5, 2), nullable=True)
    disease_severity_pct = Column(Numeric(5, 2), nullable=True)
    yield_kg_ha = Column(Numeric(10, 2), nullable=True)
    weather_summary = Column(String(255), nullable=True)
    researcher_notes = Column(Text, nullable=True)
    attachment_path = Column(String(500), nullable=True)
    attachment_name = Column(String(255), nullable=True)
    recorded_by = Column(String(255), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)


class IncidentCase(Base):
    __tablename__ = "incident_cases"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    case_number = Column(String(64), unique=True, nullable=False, index=True)
    severity = Column(String(32), nullable=False, default="medium")  # low | medium | high | critical
    category = Column(String(80), nullable=False)
    summary = Column(Text, nullable=False)
    status = Column(String(40), nullable=False, default="open")  # open | under_investigation | awaiting_information | resolved | closed
    customer_name = Column(String(150), nullable=True)
    customer_contact = Column(String(150), nullable=True)
    product_name = Column(String(200), nullable=True)
    batch_lot_number = Column(String(100), nullable=True)
    crop = Column(String(100), nullable=True)
    region = Column(String(100), nullable=True)
    incident_date = Column(String(10), nullable=True)
    description = Column(Text, nullable=True)
    ai_classification = Column(JSONB, nullable=True, default=dict)
    safety_flags = Column(JSONB, nullable=True, default=list)
    urgent_review_required = Column(Boolean, nullable=False, default=False)
    escalated = Column(Boolean, nullable=False, default=False)
    ai_reasoning = Column(Text, nullable=True)
    assigned_to = Column(String(150), nullable=True)
    root_cause = Column(Text, nullable=True)
    capa_actions = Column(Text, nullable=True)
    resolution_details = Column(Text, nullable=True)
    customer_communication = Column(Text, nullable=True)
    tenant_id = Column(String(64), nullable=False, default="enterprise_default")
    is_demo_data = Column(Boolean, nullable=False, default=True)
    created_by = Column(String(255), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)


class IncidentEvent(Base):
    __tablename__ = "incident_events"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    case_id = Column(String(36), nullable=False, index=True)
    event_type = Column(String(40), nullable=False)
    note = Column(Text, nullable=False)
    actor_email = Column(String(255), nullable=True)
    attachment_path = Column(String(500), nullable=True)
    attachment_name = Column(String(255), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
