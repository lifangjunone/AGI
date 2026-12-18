/**
 * products.json —— 评测产品事实卡类型定义
 * 对应 schemas/products.schema.json
 */

import type { EvidenceLevel } from './dimensions';

/** 能力标记：strong=官方/强证据；limited=有限或待验证；none=未见公开说明 */
export type CapabilityMark = 'strong' | 'limited' | 'none';

export type MvpRole = 'ranked' | 'reference_only';

export type PriceVerification =
  | 'official'
  | 'official_tencent_cloud'
  | 'official_help_center'
  | 'official_promo'
  | 'media_unverified'
  | 'pending_verification'
  | (string & {});

export interface Source {
  id: string;
  title: string;
  publisher?: string;
  url: string;
  kind?: string;
  accessed_at?: string;
  [key: string]: unknown;
}

export interface Category {
  /** 分层编号，如 "A" / "B" */
  layer: string;
  layer_name?: string;
  assistant_class?: string;
  secondary_layers?: string[];
  [key: string]: unknown;
}

export interface PriceTier {
  name: string;
  /** 按需/洽谈套餐可能为 null */
  price: number | null;
  price_note?: string;
  currency: string;
  billing_cycle?: string;
  verification?: PriceVerification;
  [key: string]: unknown;
}

export interface Pricing {
  currency: string;
  billing_model?: string;
  tiers: PriceTier[];
  notes?: string[];
  [key: string]: unknown;
}

export interface Capability {
  mark: CapabilityMark;
  evidence?: EvidenceLevel;
  note?: string;
  [key: string]: unknown;
}

export interface EntryPoint {
  type: string; // web | desktop | mobile | suite_embed | api ...
  detail?: string;
  url?: string;
  platforms?: string[];
  suite?: string;
  verification?: string;
  status?: string;
  [key: string]: unknown;
}

export interface EvidenceStatus {
  fact_card_level: EvidenceLevel;
  performance_measured?: boolean;
  last_verified?: string;
  note?: string;
  pending_verification?: string[];
  [key: string]: unknown;
}

export interface Product {
  id: string;
  name: string;
  name_en?: string;
  vendor: string;
  vendor_country?: string;
  category: Category;
  mvp_role: MvpRole;
  /** reference_only 产品的使用边界说明 */
  reference_scope?: string;
  positioning: string;
  target_users: string[];
  entry_points: EntryPoint[];
  pricing: Pricing;
  capability_tags: string[];
  capabilities: Record<string, Capability>;
  public_limits: string[];
  evaluation_focus: string[];
  evidence_status: EvidenceStatus;
  sources: Source[];
  [key: string]: unknown;
}

export interface ProductSelection {
  ranked_product_count: 6;
  reference_product_count: 2;
  rule: string;
  coverage_note?: string;
  [key: string]: unknown;
}

export interface ProductConventions {
  price_as_of: string;
  price_disclaimer?: string;
  capability_marks?: Record<string, string>;
  evidence_levels: Record<EvidenceLevel, string>;
  [key: string]: unknown;
}

export interface ProductsDocument {
  schema: 'eval-mvp-content/products';
  schema_version: string;
  generated_at: string;
  source_report?: string;
  report_section?: string;
  selection?: ProductSelection;
  conventions: ProductConventions;
  products: Product[];
  reference_products: Product[];
  [key: string]: unknown;
}
