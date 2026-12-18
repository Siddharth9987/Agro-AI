from typing import List, Optional
from pydantic import BaseModel, Field


class TrialPlotCreate(BaseModel):
    plot_code: str = Field(..., min_length=1, max_length=64)
    group_type: str = Field(..., pattern="^(control|treatment)$")
    treatment_name: str = Field(..., min_length=1, max_length=200)
    dosage: Optional[str] = None
    replicate_number: int = Field(default=1, ge=1, le=20)
    plot_area_sqm: Optional[float] = Field(default=None, gt=0)
    soil_type: Optional[str] = None


class TrialPlotOut(TrialPlotCreate):
    id: str
    trial_id: str


class TrialCreate(BaseModel):
    trial_code: Optional[str] = None
    title: str = Field(..., min_length=3, max_length=255)
    crop: str = Field(..., min_length=2, max_length=100)
    region: str = Field(..., min_length=2, max_length=100)
    location: str = Field(..., min_length=2, max_length=150)
    product_name: str = Field(..., min_length=2, max_length=200)
    active_ingredient: str = Field(..., min_length=2, max_length=200)
    methodology: Optional[str] = None
    start_date: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    end_date: Optional[str] = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    responsible_researcher: str = Field(..., min_length=2, max_length=150)


class TrialSummary(BaseModel):
    id: str
    trial_code: str
    title: str
    crop: str
    region: str
    location: str
    product_name: str
    active_ingredient: str
    start_date: str
    end_date: Optional[str] = None
    responsible_researcher: str
    efficacy_pct: Optional[float] = None
    status: str
    report_status: str
    is_demo_data: bool
    plot_count: int
    observation_count: int
    created_at: str


class TrialListResponse(BaseModel):
    total: int
    items: List[TrialSummary]


class ObservationOut(BaseModel):
    id: str
    trial_id: str
    plot_id: Optional[str] = None
    plot_code: Optional[str] = None
    group_type: Optional[str] = None
    treatment_name: Optional[str] = None
    observation_date: str
    crop_growth_stage: Optional[str] = None
    pest_incidence_pct: Optional[float] = None
    disease_severity_pct: Optional[float] = None
    yield_kg_ha: Optional[float] = None
    weather_summary: Optional[str] = None
    researcher_notes: Optional[str] = None
    attachment_name: Optional[str] = None
    has_attachment: bool = False
    recorded_by: Optional[str] = None
    created_at: str


class TreatmentComparisonRow(BaseModel):
    group_name: str
    group_type: str  # control | treatment
    dosage: Optional[str] = None
    observation_count: int
    mean_disease_severity_pct: Optional[float] = None
    mean_pest_incidence_pct: Optional[float] = None
    mean_yield_kg_ha: Optional[float] = None
    abbotts_efficacy_pct: Optional[float] = None
    yield_gain_pct: Optional[float] = None
    calculation_note: str


class TreatmentAnalysisOut(BaseModel):
    efficacy_method: str
    has_valid_baseline: bool
    comparisons: List[TreatmentComparisonRow]
    missing_data_flags: List[str]
    incomparable_conditions: List[str]


class TrialDetailResponse(TrialSummary):
    methodology: Optional[str] = None
    plots: List[TrialPlotOut]
    observations: List[ObservationOut]
    analysis: TreatmentAnalysisOut


class AiEvidenceResponse(BaseModel):
    trial_id: str
    ai_mode: str  # "live_local_ai" | "live_cloud_ai" | "unavailable"
    ai_provider: Optional[str] = None
    ai_model: Optional[str] = None
    is_available: bool
    summary: str
    disclaimer: str


class ReportStatusUpdate(BaseModel):
    report_status: str = Field(..., pattern="^(draft|reviewed|approved)$")
