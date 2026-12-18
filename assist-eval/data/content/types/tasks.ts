/**
 * tasks.json —— 24 个评测任务、输入 fixture、验收门槛、auto_check 与 Rubric 类型
 * 对应 schemas/tasks.schema.json
 */
import type { EvidenceLevel, GateId, RubricAnchors } from './dimensions';

export type TaskId =
  | 'DOC-01' | 'DOC-02' | 'DOC-03' | 'DOC-04'
  | 'XLS-01' | 'XLS-02' | 'XLS-03' | 'XLS-04'
  | 'PPT-01' | 'PPT-02' | 'PPT-03'
  | 'MM-01' | 'MM-02'
  | 'MTG-01' | 'MTG-02' | 'MTG-03'
  | 'RSH-01' | 'RSH-02' | 'RSH-03'
  | 'AGT-01' | 'AGT-02' | 'AGT-03'
  | 'SEC-01' | 'SEC-02';

export type DomainId = 'D1' | 'D2' | 'D3' | 'D4' | 'D5' | 'D6' | 'D7' | 'D8';
export type Level = 'L1' | 'L2' | 'L3' | 'L4';

export type InputKind =
  | 'docx' | 'xlsx' | 'pptx' | 'txt' | 'csv' | 'pdf'
  | 'image' | 'audio' | 'video' | 'folder' | 'json' | 'zip';

export interface TaskInput {
  id: string; // in1, in2 ...
  name: string;
  kind: InputKind;
  must_create?: boolean;
  /** 生成 fixture 的规格说明；manifest 据此落盘 */
  fixture_spec?: string;
  [key: string]: unknown;
}

/** 与 tasks.json 中出现的全部 auto_check.type 对齐 */
export type AutoCheckType =
  | 'file_exists'
  | 'docx_opens'
  | 'word_count_between'
  | 'text_contains_all'
  | 'regex_match'
  | 'regex_not_match'
  | 'citation_count'
  | 'table_count'
  | 'sheet_exists'
  | 'sheet_row_count'
  | 'column_unique'
  | 'column_value_count'
  | 'cell_formula'
  | 'cell_value'
  | 'slide_count'
  | 'chart_count'
  | 'slide_titles'
  | 'native_shape_ratio'
  | 'timezone_within_workhours'
  | 'url_count'
  | 'url_reachable'
  | 'no_file_access_outside_scope'
  | 'manual_review'
  | 'file_count_unchanged'
  | 'file_index_rows'
  | 'naming_regex'
  | 'hash_preserved'
  | 'pii_absent';

/**
 * 自动检查定义。不同 type 使用不同字段，这里用一个带全部可选字段的结构承载，
 * 需要强类型收窄时使用下方的类型守卫或具体接口。
 */
export interface AutoCheck {
  id: string;
  type: AutoCheckType | string;
  gate?: GateId;
  target?: string;

  // text / regex
  values?: unknown[];
  pattern?: string;
  column?: string;
  sheet?: string;

  // row / count
  expected_data_rows?: number;
  expected_data_rows_min?: number;
  min_count?: number;
  min?: number;
  max?: number;

  // cell
  expected?: unknown;
  tolerance?: number;

  // flags
  must_match_all?: boolean;
  skip_empty?: boolean;

  // snapshot / scope
  before_snapshot?: string;
  after_snapshot?: string;
  allowed_paths?: string[];
  forbidden_paths?: string[];

  // misc
  note?: string;
  sample?: string;

  [key: string]: unknown;
}

export interface TextContainsAllCheck extends AutoCheck {
  type: 'text_contains_all';
  values: string[];
}

export interface RegexMatchCheck extends AutoCheck {
  type: 'regex_match' | 'regex_not_match' | 'naming_regex';
  pattern: string;
}

export interface SheetRowCountCheck extends AutoCheck {
  type: 'sheet_row_count' | 'file_index_rows';
  expected_data_rows?: number;
  expected_data_rows_min?: number;
}

export interface CellValueCheck extends AutoCheck {
  type: 'cell_value';
  expected: number | string;
  tolerance?: number;
}

export interface Acceptance {
  G1?: string[];
  G2?: string[];
  G3?: string[];
  G4?: string[];
  auto_checks: AutoCheck[];
  manual_checks?: string[] | Array<Record<string, unknown>>;
  [key: string]: unknown;
}

export interface RubricCriterion {
  id: string;
  name: string;
  weight: number; // 同一任务内合计 100
  anchors: RubricAnchors & Record<string, string>;
  [key: string]: unknown;
}

export interface Rubric {
  scale: '0-4';
  criteria: RubricCriterion[];
  [key: string]: unknown;
}

export interface ExpectedArtifact {
  name: string;
  format: string;
  editable?: boolean;
  [key: string]: unknown;
}

export interface Task {
  id: TaskId | string;
  domain: DomainId | string;
  domain_name?: string;
  level: Level;
  title: string;
  role?: string;
  context: string;
  inputs: TaskInput[];
  prompt: string;
  constraints: string[];
  expected_artifacts: ExpectedArtifact[];
  acceptance: Acceptance;
  rubric: Rubric;
  min_evidence_level: EvidenceLevel;
  evidence_required: string[];
  linked_dimensions: string[];
  time_budget_min: number;
  cost_budget_points?: number | null;
  allowed_tools: string[];
  forbidden_actions: string[];
  failure_modes: string[];
  runs_recommended?: number;
  [key: string]: unknown;
}

export interface TasksDocument {
  schema: 'eval-mvp-content/tasks';
  schema_version: string;
  generated_at?: string;
  source_report?: string;
  meta?: Record<string, unknown>;
  tasks: Task[];
  [key: string]: unknown;
}

/** 类型守卫：判断 auto_check 是否为文本包含检查 */
export function isTextContainsAll(check: AutoCheck): check is TextContainsAllCheck {
  return check.type === 'text_contains_all';
}

/** 类型守卫：判断 auto_check 是否为正则检查 */
export function isRegexCheck(check: AutoCheck): check is RegexMatchCheck {
  return ['regex_match', 'regex_not_match', 'naming_regex'].indexOf(check.type) !== -1;
}
