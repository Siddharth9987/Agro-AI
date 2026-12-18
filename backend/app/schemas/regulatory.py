from typing import List, Optional
from pydantic import BaseModel, Field


class ActiveIngredientItem(BaseModel):
    name: str
    concentration: str


class RegulatoryDocumentSummary(BaseModel):
    id: str
    title: str
    doc_type: str
    jurisdiction: str
    status: str
    file_name: Optional[str] = None
    file_size_bytes: Optional[int] = None
    page_count: int = 0
    product_name: Optional[str] = None
    active_ingredients: List[ActiveIngredientItem] = Field(default_factory=list)
    formulation: Optional[str] = None
    mrl: Optional[str] = None
    phi: Optional[str] = None
    extraction_mode: str = "demo_mode"
    uploaded_by: Optional[str] = None
    created_at: str


class RegulatoryDocumentDetail(RegulatoryDocumentSummary):
    storage_path: Optional[str] = None
    hazard_statements: List[str] = Field(default_factory=list)
    safety_precautions: List[str] = Field(default_factory=list)
    regulatory_refs: List[str] = Field(default_factory=list)
    error_message: Optional[str] = None
    has_pdf_in_storage: bool = False


class RegulatoryLibraryResponse(BaseModel):
    total: int
    ai_mode: str
    is_demo_mode: bool
    items: List[RegulatoryDocumentSummary]


class RegulatoryQARequest(BaseModel):
    question: str = Field(..., min_length=3, max_length=1000)
    document_id: Optional[str] = None


class CitationItem(BaseModel):
    document_id: str
    document_title: str
    page_number: int
    snippet: str


class RegulatoryQAResponse(BaseModel):
    question: str
    answer: str
    ai_mode: str  # "live_local_ai" | "live_cloud_ai" | "demo_mode"
    ai_provider: Optional[str] = None
    ai_model: Optional[str] = None
    is_demo_mode: bool
    disclaimer: str
    citations: List[CitationItem]


class CompareRequest(BaseModel):
    document_ids: List[str] = Field(..., min_length=2, max_length=4)


class FieldConflict(BaseModel):
    field: str
    label: str
    has_conflict: bool
    values_by_doc: dict
    note: str


class CompareResponse(BaseModel):
    documents: List[RegulatoryDocumentDetail]
    comparisons: List[FieldConflict]
    conflict_count: int
