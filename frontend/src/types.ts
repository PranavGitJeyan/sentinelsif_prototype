export type InternalClassification = 'SIF' | 'Non-SIF' | 'Review';
export type BinaryBucket = 'SIF-potential' | 'Non-SIF-potential';
export type HumanDecision = 'Pending' | 'Confirmed' | 'Overridden';
export type UserRole = 'hse_officer' | 'admin';

export interface User {
  id: string;
  email: string;
  role: UserRole;
  full_name: string;
  created_at: string;
}

export interface ExtractedResult {
  id: string;
  report_id: string;
  internal_classification: InternalClassification;
  binary_bucket: BinaryBucket;
  primary_iogp_rule?: string | null;
  secondary_iogp_rules: string[];
  energy_source: string;
  control_failure: string;
  hazard_source: string;
  failed_barrier: string;
  worker_exposure: string;
  potential_consequence: string;
  activity: string;
  location: string;
  evidence_quote: string;
  reasoning_summary: string;
  confidence: number;
  review_required: boolean;
  extraction_failed: boolean;
  final_decision_source: string;
  guardrail_notes: string[];
  model_version: string;
  created_at: string;
}

export interface FeedbackEntry {
  id: string;
  report_id: string;
  reviewer_id: string;
  reviewer_name?: string;
  action: 'Confirm' | 'Override' | 'Edit';
  original_classification: string;
  corrected_classification: string;
  corrected_rules: string[];
  reason: string;
  approval_status: string;
  created_at: string;
}

export interface ReportDetail {
  id: string;
  raw_text: string;
  source_type: string;
  country: string;
  company_context: string;
  sector: string;
  status: string;
  created_at: string;
  extracted_result?: ExtractedResult;
  feedback_entries: FeedbackEntry[];
  conflict_detected?: boolean;
  conflicting_precedents?: any[];
}

export interface ReportSummary {
  id: string;
  short_text: string;
  source_type: string;
  country: string;
  company_context: string;
  internal_classification: InternalClassification;
  binary_bucket: BinaryBucket;
  primary_iogp_rule?: string | null;
  confidence: number;
  review_required: boolean;
  human_decision: string;
  created_at: string;
}

export interface DashboardKPIs {
  total_reports: number;
  sif_potential_count: number;
  non_sif_potential_count: number;
  review_pending_count: number;
  top_life_saving_rule?: string | null;
  fallback_count: number;
  synthetic_count: number;
  real_proxy_count: number;
}

export interface RuleDistribution {
  rule_name: string;
  count: number;
  percentage: number;
}

export interface PrecursorDensity {
  category_name: string;
  precursor_count: number;
  total_reports: number;
  precursor_density: number;
  sample_size_warning: boolean;
}

export interface BarrierRanking {
  barrier_name: string;
  failure_count: number;
  primary_energy: string;
}

export interface DatasetInfo {
  dataset_id: string;
  dataset_name: string;
  company: string;
  country: string;
  sector: string;
  source_type: string;
  row_count: number;
  status: string;
  metadata: Record<string, any>;
}

export interface ModelVersionInfo {
  id: string;
  model_name: string;
  version: string;
  base_dataset_ids: string[];
  model_type: string;
  hyperparameters: Record<string, any>;
  metrics: {
    macro_f1?: number;
    sif_recall?: number;
    nonsif_precision?: number;
    test_sample_size?: number;
    confusion_matrix?: number[][];
    [key: string]: any;
  };
  is_active: boolean;
  created_at: string;
}
