export interface UserProfile {
  id: string;
  email: string;
  full_name: string;
  role: "admin" | "analyst" | "viewer" | string;
  department: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  expires_in_minutes: number;
  user: UserProfile;
  auth_mode: "database" | "demo_fallback" | string;
}

export interface KpiSummary {
  documents_processed: number;
  active_products: number;
  forecasts_generated: number;
  field_trials_analyzed: number;
  open_incident_cases: number;
}

export interface ModuleOverview {
  id: string;
  slug: string;
  title: string;
  short_label: string;
  description: string;
  status: "foundation_ready" | "active" | string;
  primary_metric_label: string;
  primary_metric_value: string;
  secondary_metric_label: string;
  secondary_metric_value: string;
  route: string;
}

export interface MonthlyAnalyticsPoint {
  month: string;
  documents: number;
  forecasts: number;
  trials: number;
  incidents: number;
}

export interface CategoryBreakdownPoint {
  category: string;
  records: number;
  share_pct: number;
}

export interface ActivityItem {
  id: string;
  module: string;
  action: string;
  target: string;
  actor: string;
  timestamp: string;
  severity: "info" | "success" | "warning" | string;
}

export interface DashboardOverviewResponse {
  is_demo_data: boolean;
  data_notice: string;
  kpis: KpiSummary;
  modules: ModuleOverview[];
  monthly_analytics: MonthlyAnalyticsPoint[];
  category_breakdown: CategoryBreakdownPoint[];
  recent_activity: ActivityItem[];
}

export interface ActiveIngredientItem {
  name: string;
  concentration: string;
}

export interface RegulatoryDocumentSummary {
  id: string;
  title: string;
  doc_type: string;
  jurisdiction: string;
  status: string;
  file_name?: string | null;
  file_size_bytes?: number | null;
  page_count: number;
  product_name?: string | null;
  active_ingredients: ActiveIngredientItem[];
  formulation?: string | null;
  mrl?: string | null;
  phi?: string | null;
  extraction_mode: string;
  uploaded_by?: string | null;
  created_at: string;
}

export interface RegulatoryDocumentDetail extends RegulatoryDocumentSummary {
  storage_path?: string | null;
  hazard_statements: string[];
  safety_precautions: string[];
  regulatory_refs: string[];
  error_message?: string | null;
  has_pdf_in_storage: boolean;
}

export interface RegulatoryLibraryResponse {
  total: number;
  ai_mode: string;
  is_demo_mode: boolean;
  items: RegulatoryDocumentSummary[];
}

export interface CitationItem {
  document_id: string;
  document_title: string;
  page_number: number;
  snippet: string;
}

export interface RegulatoryQAResponse {
  question: string;
  answer: string;
  ai_mode: string;
  is_demo_mode: boolean;
  disclaimer: string;
  citations: CitationItem[];
}

export interface FieldConflict {
  field: string;
  label: string;
  has_conflict: boolean;
  values_by_doc: Record<string, string>;
  note: string;
}

export interface CompareResponse {
  documents: RegulatoryDocumentDetail[];
  comparisons: FieldConflict[];
  conflict_count: number;
}

export interface AiHealthStatus {
  provider: string;
  model: string;
  connected: boolean;
  status: string;
  label: string;
  message: string;
}

export interface ForecastSeriesPoint {
  period: string;
  season: string;
  data_type: "actual" | "predicted" | string;
  actual_volume_mt?: number | null;
  predicted_volume_mt?: number | null;
  lower_bound_mt?: number | null;
  upper_bound_mt?: number | null;
}

export interface InventoryAlertItem {
  product_sku: string;
  product_name: string;
  crop: string;
  region: string;
  season: string;
  next_3m_forecast_mt: number;
  current_inventory_mt: number;
  safety_stock_mt: number;
  recommended_order_mt: number;
  coverage_days: number;
  risk_status: "stockout_risk" | "optimal" | "excess_inventory" | string;
  confidence_score: number;
}

export interface ForecastingSummaryMetrics {
  total_historical_mt: number;
  next_3m_predicted_mt: number;
  stockout_risk_count: number;
  excess_inventory_count: number;
  optimal_sku_count: number;
  forecast_method: string;
}

export interface ForecastingOverviewResponse {
  is_demo_data: boolean;
  data_notice: string;
  filters: Record<string, string | number>;
  available_skus: string[];
  available_regions: string[];
  available_crops: string[];
  metrics: ForecastingSummaryMetrics;
  time_series: ForecastSeriesPoint[];
  inventory_alerts: InventoryAlertItem[];
}

export interface ForecastGenerateResponse {
  generated_count: number;
  horizon_months: number;
  method: string;
  is_demo_data: boolean;
  ai_explanation?: string | null;
  ai_mode: string;
  overview: ForecastingOverviewResponse;
}

export interface ImportSalesResponse {
  imported_rows: number;
  skipped_rows: number;
  validation_warnings: string[];
  message: string;
}

export interface TrialPlotOut {
  id: string;
  trial_id: string;
  plot_code: string;
  group_type: "control" | "treatment" | string;
  treatment_name: string;
  dosage?: string | null;
  replicate_number: number;
  plot_area_sqm?: number | null;
  soil_type?: string | null;
}

export interface TrialSummary {
  id: string;
  trial_code: string;
  title: string;
  crop: string;
  region: string;
  location: string;
  product_name: string;
  active_ingredient: string;
  start_date: string;
  end_date?: string | null;
  responsible_researcher: string;
  efficacy_pct?: number | null;
  status: string;
  report_status: "draft" | "reviewed" | "approved" | string;
  is_demo_data: boolean;
  plot_count: number;
  observation_count: number;
  created_at: string;
}

export interface TrialListResponse {
  total: number;
  items: TrialSummary[];
}

export interface ObservationOut {
  id: string;
  trial_id: string;
  plot_id?: string | null;
  plot_code?: string | null;
  group_type?: string | null;
  treatment_name?: string | null;
  observation_date: string;
  crop_growth_stage?: string | null;
  pest_incidence_pct?: number | null;
  disease_severity_pct?: number | null;
  yield_kg_ha?: number | null;
  weather_summary?: string | null;
  researcher_notes?: string | null;
  attachment_name?: string | null;
  has_attachment: boolean;
  recorded_by?: string | null;
  created_at: string;
}

export interface TreatmentComparisonRow {
  group_name: string;
  group_type: string;
  dosage?: string | null;
  observation_count: number;
  mean_disease_severity_pct?: number | null;
  mean_pest_incidence_pct?: number | null;
  mean_yield_kg_ha?: number | null;
  abbotts_efficacy_pct?: number | null;
  yield_gain_pct?: number | null;
  calculation_note: string;
}

export interface TreatmentAnalysisOut {
  efficacy_method: string;
  has_valid_baseline: boolean;
  comparisons: TreatmentComparisonRow[];
  missing_data_flags: string[];
  incomparable_conditions: string[];
}

export interface TrialDetailResponse extends TrialSummary {
  methodology?: string | null;
  plots: TrialPlotOut[];
  observations: ObservationOut[];
  analysis: TreatmentAnalysisOut;
}

export interface AiEvidenceResponse {
  trial_id: string;
  ai_mode: string;
  is_available: boolean;
  summary: string;
  disclaimer: string;
}

export interface IncidentEventOut {
  id: string;
  case_id: string;
  event_type: string;
  note: string;
  actor_email?: string | null;
  attachment_name?: string | null;
  has_attachment: boolean;
  created_at: string;
}

export interface IncidentCaseSummary {
  id: string;
  case_number: string;
  severity: "low" | "medium" | "high" | "critical" | string;
  category: string;
  summary: string;
  status: string;
  customer_name?: string | null;
  product_name?: string | null;
  batch_lot_number?: string | null;
  crop?: string | null;
  region?: string | null;
  incident_date?: string | null;
  safety_flags: string[];
  urgent_review_required: boolean;
  escalated: boolean;
  assigned_to?: string | null;
  is_demo_data: boolean;
  created_at: string;
}

export interface TrendCount {
  label: string;
  count: number;
}

export interface IncidentOverviewResponse {
  total: number;
  open_count: number;
  urgent_safety_count: number;
  critical_high_count: number;
  resolved_count: number;
  by_category: TrendCount[];
  by_severity: TrendCount[];
  by_region: TrendCount[];
  by_status: TrendCount[];
  items: IncidentCaseSummary[];
}

export interface IncidentCaseDetail extends IncidentCaseSummary {
  customer_contact?: string | null;
  description?: string | null;
  ai_classification: Record<string, unknown>;
  ai_reasoning?: string | null;
  root_cause?: string | null;
  capa_actions?: string | null;
  resolution_details?: string | null;
  customer_communication?: string | null;
  events: IncidentEventOut[];
}

export interface IncidentAiEvidenceResponse {
  case_id: string;
  ai_mode: string;
  is_available: boolean;
  summary: string;
  recurring_patterns: string[];
  disclaimer: string;
}
