/**
 * dimensions.json —— 评测维度、0-5 锚点与权重画像类型定义
 * 对应 schemas/dimensions.schema.json
 */

export type Axis = 'capability' | 'delivery';

/** 证据等级 E0-E4（产品事实卡、任务最低证据、运行证据包共用） */
export type EvidenceLevel = 'E0' | 'E1' | 'E2' | 'E3' | 'E4';

export type DimensionId =
  | 'd1' | 'd2' | 'd3' | 'd4' | 'd5'
  | 'd6' | 'd7' | 'd8' | 'd9' | 'd10';

/** 产品维度评分锚点（0-5） */
export type DimensionAnchors = Record<'0' | '1' | '2' | '3' | '4' | '5', string>;

/** 任务级 Rubric 锚点（0-4），见 tasks.ts */
export type RubricAnchors = Record<'0' | '1' | '2' | '3' | '4', string>;

export interface GenericAnchor {
  score: number;
  label: string;
  definition?: string;
  [key: string]: unknown;
}

export interface DimensionScale {
  id: string;
  min: 0;
  max: 5;
  allowed_step?: number;
  score_to_100?: string;
  generic_anchors?: GenericAnchor[];
  note?: string;
  [key: string]: unknown;
}

export type GateId = 'G1' | 'G2' | 'G3' | 'G4';

export interface TaskScoreGates {
  G1_fail?: string;
  G2_fail?: string;
  G3_fail?: string;
  G4_fail?: string;
  otherwise?: string;
  [key: string]: unknown;
}

export interface Aggregation {
  difficulty_weights?: Partial<Record<'L1' | 'L2' | 'L3' | 'L4', number>>;
  dimension_score_formula?: string;
  total_formula?: string;
  task_score_gates?: TaskScoreGates;
  pass_definition?: string;
  reliability_metric?: string;
  [key: string]: unknown;
}

export interface Axes {
  capability_axis?: DimensionId[];
  delivery_axis?: DimensionId[];
  quadrant_rule?: string;
  [key: string]: unknown;
}

export interface Dimension {
  id: DimensionId;
  code: string;
  name: string;
  axis: Axis;
  definition: string;
  observation_points: string[];
  /** 可为组合口径，如 "E3/E4"、"E0 + E2/E4" */
  min_evidence: string;
  anchors: DimensionAnchors;
  [key: string]: unknown;
}

export type WeightMap = Record<DimensionId, number>;

export interface WeightProfile {
  id: string;
  name: string;
  use_when?: string;
  weights: WeightMap;
  /** 恒为 100 */
  sum: 100;
  [key: string]: unknown;
}

export interface DimensionsDocument {
  schema: 'eval-mvp-content/dimensions';
  schema_version: string;
  generated_at?: string;
  source_report?: string;
  scale: DimensionScale;
  aggregation: Aggregation;
  axes?: Axes;
  dimensions: Dimension[];
  weight_profiles: WeightProfile[];
  weight_rules?: string[];
  [key: string]: unknown;
}
