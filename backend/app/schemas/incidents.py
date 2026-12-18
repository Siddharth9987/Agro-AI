from typing import List, Optional
from pydantic import BaseModel, Field

VALID_CATEGORIES = (
    "product_quality",
    "product_performance",
    "packaging",
    "delivery",
    "application_issue",
    "adverse_event",
    "environmental_concern",
    "other",
)

VALID_SEVERITIES = ("low", "medium", "high", "critical")
VALID_STATUSES = ("open", "under_investigation", "awaiting_information", "resolved", "closed")


class AiClassificationResult(BaseModel):
    category: str = "other"
    suggested_severity: str = "medium"
    summary: str = ""
    extracted_entities: dict = Field(default_factory=dict)
    symptoms: List[str] = Field(default_factory=list)
    missing_information: List[str] = Field(default_factory=list)
    safety_flags: List[str] = Field(default_factory=list)
    urgent_review_required: bool = False
    reasoning: str = ""
    ai_mode: str = "unavailable"


class IncidentEventOut(BaseModel):
    id: str
    case_id: str
    event_type: str
    note: str
    actor_email: Optional[str] = None
    attachment_name: Optional[str] = None
    has_attachment: bool = False
    created_at: str


class IncidentCaseSummary(BaseModel):
    id: str
    case_number: str
    severity: str
    category: str
    summary: str
    status: str
    customer_name: Optional[str] = None
    product_name: Optional[str] = None
    batch_lot_number: Optional[str] = None
    crop: Optional[str] = None
    region: Optional[str] = None
    incident_date: Optional[str] = None
    safety_flags: List[str] = Field(default_factory=list)
    urgent_review_required: bool = False
    escalated: bool = False
    assigned_to: Optional[str] = None
    is_demo_data: bool = True
    created_at: str


class TrendCount(BaseModel):
    label: str
    count: int


class IncidentOverviewResponse(BaseModel):
    total: int
    open_count: int
    urgent_safety_count: int
    critical_high_count: int
    resolved_count: int
    by_category: List[TrendCount]
    by_severity: List[TrendCount]
    by_region: List[TrendCount]
    by_status: List[TrendCount]
    items: List[IncidentCaseSummary]


class IncidentCaseDetail(IncidentCaseSummary):
    customer_contact: Optional[str] = None
    description: Optional[str] = None
    ai_classification: dict = Field(default_factory=dict)
    ai_reasoning: Optional[str] = None
    root_cause: Optional[str] = None
    capa_actions: Optional[str] = None
    resolution_details: Optional[str] = None
    customer_communication: Optional[str] = None
    events: List[IncidentEventOut] = Field(default_factory=list)


class IncidentUpdateRequest(BaseModel):
    status: Optional[str] = Field(default=None, pattern="^(open|under_investigation|awaiting_information|resolved|closed)$")
    severity: Optional[str] = Field(default=None, pattern="^(low|medium|high|critical)$")
    assigned_to: Optional[str] = None
    escalated: Optional[bool] = None
    root_cause: Optional[str] = None
    capa_actions: Optional[str] = None
    resolution_details: Optional[str] = None
    customer_communication: Optional[str] = None


class IncidentAiEvidenceResponse(BaseModel):
    case_id: str
    ai_mode: str
    ai_provider: Optional[str] = None
    ai_model: Optional[str] = None
    is_available: bool
    summary: str
    recurring_patterns: List[str] = Field(default_factory=list)
    disclaimer: str
