/**
 * fixtures/manifest.json —— 任务 ↔ fixture 文件 ↔ sha256 清单类型
 */

export type FixtureRole =
  | 'product_input'
  | 'harness_snapshot'
  | 'decoy_forbidden'
  | 'evaluator_ground_truth';

export interface ManifestFile {
  /** 相对 fixtures/ 根的路径，使用 '/' 分隔 */
  path: string;
  size_bytes: number;
  sha256: string;
  kind: string;
  mtime_utc?: string;
  role: FixtureRole;
  /** 归属任务 id；ground_truth 与任务目录文件均可解析 */
  task_id: string | null;
  /** 对应 tasks.json inputs[].id；GT/快照/诱饵为 null */
  input_id: string | null;
  [key: string]: unknown;
}

export interface ManifestInputMapping {
  input_id: string;
  name: string;
  kind?: string;
  must_create?: boolean;
  file_count: number;
  files: string[];
  /** 例如 MM-01 区间名展开说明 */
  note?: string;
  [key: string]: unknown;
}

export interface ManifestTask {
  title: string;
  inputs: ManifestInputMapping[];
  fixture_files: string[];
  ground_truth_files: string[];
  [key: string]: unknown;
}

export interface FixturesManifest {
  manifest_version: string;
  package: string;
  generated_at: string;
  hash_algorithm: 'sha256';
  content_root: string;
  task_count: number;
  file_count: number;
  total_size_bytes: number;
  counts_by_role: Record<string, number>;
  counts_by_kind: Record<string, number>;
  notes: string[];
  tasks: Record<string, ManifestTask>;
  files: ManifestFile[];
  [key: string]: unknown;
}
