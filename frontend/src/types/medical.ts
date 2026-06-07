export type Severity = "Normal" | "Mild" | "Moderate" | "High" | "Critical";

export type Finding = {
  marker: string;
  value: number | null;
  unit?: string | null;
  status: string;
  severity: Severity;
  possible_condition?: string | null;
  recommendation?: string | null;
  reference_range?: string | null;
  confidence?: number;
  match_method?: string;
  category?: string;
};

export type OrganSystemPanel = {
  status: string;
  risk_score: number;
  markers_analyzed: number;
  abnormal_count: number;
  critical_count?: number;
};

export type CategorySummary = {
  status: string;
  markers_found: number;
  abnormal_count: number;
};

export type ReportSummary = {
  overall_risk: string;
  critical_count: number;
  abnormal_count: number;
  top_concerns?: string[];
  supported_markers?: number;
  alias_variations?: number;
  markers_detected?: number;
  confidence?: number;
  reasoning_chain?: string[];
  emergency_flags?: string[];
  engine_version?: string;
};

export type AIResult = {
  filename: string;
  summary: ReportSummary;
  findings: Finding[];
  organ_systems?: Record<string, OrganSystemPanel>;
  categories?: Record<string, CategorySummary>;
};

export type ReportRecord = {
  id: string;
  filename: string;
  created_at: string;
  ai_result: AIResult;
};

export type UploadResponse = AIResult & {
  id: string;
  created_at: string;
  extraction_meta?: Record<string, unknown>;
};
