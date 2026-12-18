/**
 * sample-data.json —— 虚构示例运行（仅演示，禁止计入真实统计）类型
 * 对应 schemas/sample-data.schema.json
 */
import type { EvidenceLevel } from './dimensions';

export type GateResult = 'pass' | 'fail' | 'blocked' | 'na' | string;
export type AutoCheckResultStatus = 'pass' | 'fail' | 'error' | 'skipped';

export interface Reviewer {
  reviewer_id: string;
  display_name: string;
  role?: string;
  [key: string]: unknown;
}

export interface GateResults {
  G1: GateResult;
  G2: GateResult;
  G3: GateResult;
  G4: GateResult;
  [key: string]: GateResult;
}

export interface AutoCheckResult {
  check_id: string;
  type: string;
  result: AutoCheckResultStatus | string;
  detail?: string;
  [key: string]: unknown;
}

export interface RubricScore {
  criterion_id: string;
  anchor: number; // 0-4
  weight: number;
  [key: string]: unknown;
}

export interface DimensionScore {
  dimension_id: string; // d1..d10
  score_5: number; // 0-5
  note?: string;
  [key: string]: unknown;
}

export interface ReviewBreakdown {
  reviewer_a?: { q?: number; submitted?: boolean; rationale?: string };
  reviewer_b?: { q?: number; submitted?: boolean; rationale?: string };
  difference_q?: number;
  adjudication_required?: boolean;
  final_q?: number;
  [key: string]: unknown;
}

export interface RunCost {
  seat_amortized_cny?: number;
  credits_cny?: number;
  addon_cny?: number;
  rework_minutes?: number;
  hourly_rate_cny?: number;
  rework_cny?: number;
  [key: string]: unknown;
}

export interface SampleRun {
  run_id: string;
  is_sample: true;
  product_id: string;
  task_id: string;
  run_index: number;
  started_at: string; // ISO 8601
  duration_sec: number;
  evidence_level: EvidenceLevel;
  evidence_pack_path?: string;
  gates: GateResults;
  auto_checks: AutoCheckResult[];
  rubric_scores: RubricScore[];
  /** 任务 Rubric 加权质量分 0-100 */
  q: number;
  /** 经门槛折算后的任务分 0-100 */
  task_score: number;
  passed: boolean;
  partial?: boolean;
  failure_modes?: string[];
  dimension_scores?: DimensionScore[];
  review?: ReviewBreakdown;
  cost?: RunCost;
  [key: string]: unknown;
}

export interface CpstExample {
  currency?: string;
  total_seat_amortized?: number;
  total_credits?: number;
  total_addon?: number;
  total_rework?: number;
  total_cost_incl_rework?: number;
  successful_tasks?: number;
  cpst_incl_rework?: number;
  cpst_excl_rework?: number;
  formula?: string;
  [key: string]: unknown;
}

export interface ScorecardRow {
  product_id: string;
  category_layer?: string;
  total_100: number;
  pass2?: number;
  cpst_incl_rework?: number;
  veto?: boolean;
  evidence_level?: EvidenceLevel | string;
  conclusion?: string;
  [key: string]: unknown;
}

export interface SampleProjectRollup {
  is_sample?: boolean;
  project_id: string;
  weight_profile_id?: string;
  note?: string;
  cpst_example?: CpstExample;
  scorecard_rows: ScorecardRow[];
  [key: string]: unknown;
}

export interface SampleDataDocument {
  is_sample_data: true;
  data_classification: string;
  sample_warning: string;
  schema: 'eval-mvp-content/sample-data';
  schema_version: string;
  generated_at?: string;
  disclaimer_for_ui?: string;
  weight_profile_id?: string;
  reviewers: Reviewer[];
  runs: SampleRun[];
  sample_project_rollup: SampleProjectRollup;
  [key: string]: unknown;
}
