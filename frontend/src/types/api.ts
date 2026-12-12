export type RoundingMode = 'FLOOR_RUB';

export type RecommendationScope = 'all' | 'my_cards';

export type ReasonCode =
  | 'OK'
  | 'FALLBACK_ALL_PURCHASES'
  | 'LIMIT_CAPPED'
  | 'LIMIT_EXHAUSTED'
  | 'MIN_PURCHASE_NOT_MET'
  | 'CATEGORY_NOT_SUPPORTED'
  | 'CATEGORY_NOT_SELECTED';

export interface Bank {
  id: string;
  slug: string;
  name: string;
  accent_color: string;
}

export interface Category {
  id: string;
  code: string;
  name: string;
  icon: string;
  is_fallback: boolean;
}

export interface CashbackRule {
  id: string;
  card_id: string;
  category_code: string;
  category_name: string;
  rate_percent: string; // Decimal string, e.g. "5.00"
  monthly_limit_rub: string | null; // Decimal string or null if unlimited
  min_purchase_rub: string; // Decimal string, e.g. "100.00"
  rounding_mode: RoundingMode;
  valid_from: string; // YYYY-MM-DD
  valid_to: string | null; // YYYY-MM-DD | null
  requires_monthly_selection: boolean;
  rule_hash: string;
}

export interface CardSummary {
  id: string;
  slug: string;
  name: string;
  bank: Bank;
  apply_url: string;
  is_active: boolean;
  requires_category_selection: boolean;
  max_selected_categories: number;
  reward_label: string;
  is_cash_rub: boolean;
  highlights: string;
  caveats: string[];
  top_categories: Array<{
    category_code: string;
    category_name: string;
    rate_percent: string;
  }>;
}

export interface CardDetail extends CardSummary {
  rules: CashbackRule[];
  expired_rules_count: number;
}

export interface RecommendationRequest {
  category_code: string;
  amount_rub: string;
  scope: RecommendationScope;
}

export interface RecommendationItem {
  rank: number;
  card_id: string;
  card_slug: string;
  card_name: string;
  bank_name: string;
  bank_slug: string;
  bank_accent: string;
  reward_label: string;
  is_cash_rub: boolean;
  cashback_rub: string;
  applied_rate_percent: string;
  is_fallback_rate: boolean;
  is_limit_capped: boolean;
  is_user_card: boolean;
  remaining_limit_rub: string | null;
  monthly_limit_rub: string | null;
  valid_until: string | null;
  explanation: string;
  reason_code: ReasonCode;
  apply_url: string;
}

export interface BetterCatalogOffer {
  card_id: string;
  card_name: string;
  bank_name: string;
  cashback_rub: string;
  delta_rub: string;
  applied_rate_percent: string;
  apply_url: string;
}

export interface RecommendationResponse {
  query: {
    category: string;
    amount_rub: string;
    scope: RecommendationScope;
  };
  top_3: RecommendationItem[];
  all_results: RecommendationItem[];
  better_catalog_offer: BetterCatalogOffer | null;
  applied_rounding: RoundingMode;
  calculated_at: string;
}

export interface UserCard {
  id: string;
  card_id: string;
  card: CardDetail;
  custom_label: string | null;
  selected_category_codes: string[];
  used_cashback_rub: string;
  period_ym: string;
}

export interface PurchaseStatEntry {
  id: string;
  card_id: string;
  card_name: string;
  bank_name: string;
  category_code: string;
  category_name: string;
  amount_rub: string;
  cashback_rub: string;
  created_at: string;
}

export interface MonthlyStatsResponse {
  period_ym: string;
  total_cashback_rub: string;
  total_spent_rub: string;
  purchases_count: number;
  recent_purchases: PurchaseStatEntry[];
}

export interface Account {
  id: string;
  email: string;
  created_at: string;
}

export interface VoiceParseResponse {
  transcript: string;
  amount_rub: string | null;
  category_code: string | null;
  category_name: string | null;
  merchant_id: string | null;
  merchant_name: string | null;
  parser_source: 'rules' | 'qwen' | 'hybrid';
  confidence: 'high' | 'medium' | 'low';
  matched_hint: string;
}

export interface VoiceStatusResponse {
  stt_available: boolean;
  stt_model: string;
  llm_enabled: boolean;
  llm_model: string;
}
