export type NavTab = "overview" | "ingestion" | "agent" | "reviews" | "alerts";

export interface PeriodKpis {
  period: string;
  previous_period: string | null;
  site: string;
  total_complaints: number;
  complaints_mom_pct: number;
  resolved_complaints: number;
  open_complaints: number;
  high_priority_open: number;
  sla_breaches: number;
  sla_breaches_delta: number;
  sla_compliance_pct: number;
  sla_compliance_delta_pts: number;
  avg_resolution_hours: number;
  maintenance_spend_usd: number;
  maintenance_budget_usd: number;
  previous_maintenance_spend_usd: number;
  maintenance_mom_pct: number;
  budget_variance_usd: number;
  budget_variance_pct: number;
  electricity_kwh: number;
  electricity_mom_pct: number;
  utility_cost_usd: number;
  avg_occupancy_pct: number;
  carbon_tons: number;
}

export interface MonthlyTrendPoint {
  period: string;
  complaints: number;
  resolved: number;
  open: number;
  sla_breaches: number;
  sla_compliance_pct: number;
  maintenance_spend_usd: number;
  maintenance_budget_usd: number;
  electricity_kwh: number;
}

export interface CategoryBreakdownItem {
  category: string;
  spend_usd: number;
  budget_usd: number;
  variance_usd: number;
  variance_pct: number;
  mom_pct: number;
}

export interface VendorScorecardItem {
  vendor_name: string;
  service_line: string;
  contract_tier: string;
  total_tickets: number;
  open_tickets: number;
  sla_breaches: number;
  sla_compliance_pct: number;
  sla_target_pct: number;
  status: "On Target" | "Watch" | "At Risk";
  avg_resolution_hours: number;
  spend_usd: number;
}

export interface SiteMatrixItem {
  site: string;
  region: string;
  complaints: number;
  open_complaints: number;
  sla_breaches: number;
  sla_compliance_pct: number;
  maintenance_spend_usd: number;
  budget_variance_pct: number;
  electricity_kwh: number;
}

export interface PriorityIssue {
  ticket_id: string;
  period: string;
  site: string;
  category: string;
  priority: string;
  status: string;
  vendor_name: string;
  resolution_hours: number;
  sla_target_hours: number;
  sla_breached: boolean;
  summary: string;
}

export interface DashboardSummary {
  available_periods: string[];
  available_sites: string[];
  kpis: PeriodKpis;
  monthly_trend: MonthlyTrendPoint[];
  category_breakdown: CategoryBreakdownItem[];
  vendor_scorecard: VendorScorecardItem[];
  site_matrix: SiteMatrixItem[];
  priority_issues: PriorityIssue[];
}

export interface QbrComparison {
  current_quarter: string;
  previous_quarter: string;
  site: string;
  current: {
    quarter: string;
    total_complaints: number;
    resolved_complaints: number;
    open_complaints: number;
    sla_breaches: number;
    sla_compliance_pct: number;
    avg_resolution_hours: number;
    maintenance_spend_usd: number;
    maintenance_budget_usd: number;
    budget_variance_pct: number;
    electricity_kwh: number;
    utility_cost_usd: number;
  };
  previous: {
    quarter: string;
    total_complaints: number;
    resolved_complaints: number;
    open_complaints: number;
    sla_breaches: number;
    sla_compliance_pct: number;
    avg_resolution_hours: number;
    maintenance_spend_usd: number;
    maintenance_budget_usd: number;
    budget_variance_pct: number;
    electricity_kwh: number;
    utility_cost_usd: number;
  };
  deltas: {
    complaints_pct: number;
    sla_breaches_delta: number;
    sla_compliance_delta_pts: number;
    maintenance_spend_pct: number;
    maintenance_spend_usd: number;
    electricity_kwh_pct: number;
  };
  category_bridge: Array<{
    category: string;
    current_usd: number;
    previous_usd: number;
    delta_usd: number;
    delta_pct: number;
  }>;
}

export interface ValidationIssue {
  row: number;
  field: string;
  severity: "Error" | "Warning";
  message: string;
  sheet?: string;
}

export interface IngestionBatch {
  batch_id: string;
  filename: string;
  dataset_type: string;
  status: "Validated" | "Committed" | "Rejected";
  total_rows: number;
  valid_rows: number;
  duplicate_rows: number;
  error_rows: number;
  warning_rows: number;
  issues: ValidationIssue[];
  preview_rows: Record<string, unknown>[];
  created_at: string | null;
  committed_at: string | null;
  affected_periods?: string[];
  alerts_triggered?: number;
}

export interface AgentToolTrace {
  tool: string;
  args: Record<string, unknown>;
  duration_ms: number;
  result_preview: unknown;
}

export interface AgentEvidence {
  type: string;
  ref: string;
  detail: string;
}

export interface AgentResponse {
  mode: string;
  period: string;
  site: string;
  answer: string;
  recommended_actions: string[];
  tool_trace: AgentToolTrace[];
  evidence: AgentEvidence[];
}

export interface BusinessReview {
  review_id: string;
  review_type: "MBR" | "QBR";
  title: string;
  period_label: string;
  site_scope: string;
  status: "Draft" | "In Review" | "Approved" | "Changes Requested";
  executive_summary: string;
  key_findings: string[];
  recommended_actions: string[];
  metrics: Record<string, unknown>;
  reviewer_name: string | null;
  reviewer_notes: string;
  created_at: string | null;
  updated_at: string | null;
  approved_at: string | null;
}

export interface OperationalAlert {
  id: number;
  alert_key: string;
  period: string;
  site: string;
  rule_type: string;
  severity: "Critical" | "High" | "Medium";
  status: "Open" | "Acknowledged" | "Escalated" | "Resolved";
  title: string;
  detail: string;
  evidence_ref: string;
  owner: string;
  created_at: string | null;
}
