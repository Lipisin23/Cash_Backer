import {
  INITIAL_USER_CARDS,
  SEED_BANKS,
  SEED_CARDS,
  SEED_CATEGORIES,
  SEED_RULES,
  type SeedCard,
} from './mockData';
import type {
  Account,
  Bank,
  BetterCatalogOffer,
  CardDetail,
  CardSummary,
  CashbackRule,
  Category,
  MonthlyStatsResponse,
  PurchaseStatEntry,
  ReasonCode,
  RecommendationItem,
  RecommendationRequest,
  RecommendationResponse,
  UserCard,
} from '../types/api';

const STORAGE_KEYS = {
  SESSION_TOKEN: 'sovetnik_session_token',
  USER_CARDS: 'sovetnik_user_cards_v2',
  STATS: 'sovetnik_stats_v2',
  ACCOUNT_EMAIL: 'sovetnik_account_email',
} as const;

interface StoredUserCard {
  id: string;
  card_id: string;
  custom_label: string | null;
  selected_category_codes: string[];
  used_cashback_rub: string;
  period_ym: string;
}

function getCurrentDateIso(): string {
  const now = new Date();
  const y = now.getFullYear();
  const m = String(now.getMonth() + 1).padStart(2, '0');
  const d = String(now.getDate()).padStart(2, '0');
  return `${y}-${m}-${d}`;
}

function getCurrentPeriodYm(): string {
  return getCurrentDateIso().slice(0, 7);
}

export function getOrCreateSessionToken(): string {
  let token = localStorage.getItem(STORAGE_KEYS.SESSION_TOKEN);
  if (!token) {
    token = `anon_${Math.random().toString(36).slice(2, 10)}_${Date.now().toString(36)}`;
    localStorage.setItem(STORAGE_KEYS.SESSION_TOKEN, token);
  }
  return token;
}

export function rotateSessionToken(): string {
  const token = `anon_${Math.random().toString(36).slice(2, 10)}_${Date.now().toString(36)}`;
  localStorage.setItem(STORAGE_KEYS.SESSION_TOKEN, token);
  return token;
}

export function setSessionToken(token: string): void {
  localStorage.setItem(STORAGE_KEYS.SESSION_TOKEN, token);
}

/** Parse decimal string like "2500.50" into integer kopeks (cents) without float error. */
function parseDecimalToCents(raw: string): bigint {
  const cleaned = raw.trim().replace(',', '.');
  if (!/^\d+(\.\d+)?$/.test(cleaned)) {
    return 0n;
  }
  const [wholePart, fracPart = ''] = cleaned.split('.');
  const paddedFrac = (fracPart + '00').slice(0, 2);
  return BigInt(wholePart) * 100n + BigInt(paddedFrac);
}

function formatCentsToDecimal(cents: bigint): string {
  const sign = cents < 0n ? '-' : '';
  const abs = cents < 0n ? -cents : cents;
  const whole = abs / 100n;
  const frac = abs % 100n;
  return `${sign}${whole.toString()}.${frac.toString().padStart(2, '0')}`;
}

function getBankById(bankId: string): Bank {
  return (
    SEED_BANKS.find((b) => b.id === bankId) ?? {
      id: bankId,
      slug: 'unknown',
      name: 'Банк',
      accent_color: '#64748b',
    }
  );
}

function isRuleActiveOnDate(rule: CashbackRule, dateIso: string): boolean {
  const startsOk = rule.valid_from <= dateIso;
  const endsOk = rule.valid_to === null || dateIso < rule.valid_to;
  return startsOk && endsOk;
}

function buildCardDetail(seed: SeedCard, currentDate: string): CardDetail {
  const allCardRules = SEED_RULES.filter((r) => r.card_id === seed.id);
  const activeRules = allCardRules.filter((r) => isRuleActiveOnDate(r, currentDate));
  const expiredCount = allCardRules.length - activeRules.length;

  const topCategories = [...activeRules]
    .filter((r) => r.category_code !== 'ALL_PURCHASES')
    .sort((a, b) => Number(parseDecimalToCents(b.rate_percent) - parseDecimalToCents(a.rate_percent)))
    .slice(0, 3)
    .map((r) => ({
      category_code: r.category_code,
      category_name: r.category_name,
      rate_percent: r.rate_percent,
    }));

  return {
    id: seed.id,
    slug: seed.slug,
    name: seed.name,
    bank: getBankById(seed.bank_id),
    apply_url: seed.apply_url,
    is_active: seed.is_active,
    requires_category_selection: seed.requires_category_selection,
    max_selected_categories: seed.max_selected_categories,
    reward_label: seed.reward_label,
    is_cash_rub: seed.is_cash_rub,
    highlights: seed.highlights,
    caveats: seed.caveats,
    top_categories: topCategories,
    rules: activeRules,
    expired_rules_count: expiredCount,
  };
}

function loadStoredUserCards(): StoredUserCard[] {
  const periodYm = getCurrentPeriodYm();
  const raw = localStorage.getItem(STORAGE_KEYS.USER_CARDS);
  if (!raw) {
    const initial: StoredUserCard[] = INITIAL_USER_CARDS.map((item) => ({
      ...item,
      period_ym: periodYm,
    }));
    localStorage.setItem(STORAGE_KEYS.USER_CARDS, JSON.stringify(initial));
    return initial;
  }
  try {
    const parsed = JSON.parse(raw) as StoredUserCard[];
    return parsed.map((uc) =>
      uc.period_ym === periodYm
        ? uc
        : { ...uc, period_ym: periodYm, used_cashback_rub: '0.00' }
    );
  } catch {
    return [];
  }
}

function saveStoredUserCards(cards: StoredUserCard[]): void {
  localStorage.setItem(STORAGE_KEYS.USER_CARDS, JSON.stringify(cards));
}

function loadStoredPurchases(): PurchaseStatEntry[] {
  const raw = localStorage.getItem(STORAGE_KEYS.STATS);
  if (!raw) return [];
  try {
    return JSON.parse(raw) as PurchaseStatEntry[];
  } catch {
    return [];
  }
}

function saveStoredPurchases(items: PurchaseStatEntry[]): void {
  localStorage.setItem(STORAGE_KEYS.STATS, JSON.stringify(items));
}

/**
 * Pure deterministic calculation engine mirroring Section 5 of Архитектура_Советник.docx.
 */
function calculateCardRecommendation(
  card: CardDetail,
  categoryCode: string,
  amountRubCents: bigint,
  userCard: StoredUserCard | undefined,
  scope: 'all' | 'my_cards'
): Omit<RecommendationItem, 'rank'> {
  const isUserCard = Boolean(userCard);
  const categoryObj = SEED_CATEGORIES.find((c) => c.code === categoryCode);
  const categoryName = categoryObj ? categoryObj.name : categoryCode;

  // Step 1 already filtered active rules in buildCardDetail
  const directRule = card.rules.find((r) => r.category_code === categoryCode);
  const fallbackRule = card.rules.find((r) => r.category_code === 'ALL_PURCHASES');

  let chosenRule: CashbackRule | undefined;
  let isFallback = false;
  let notSelectedNote = '';

  if (directRule) {
    if (
      isUserCard &&
      directRule.requires_monthly_selection &&
      !userCard!.selected_category_codes.includes(categoryCode)
    ) {
      // Category not activated in "Мои карты" -> fallback to ALL_PURCHASES
      if (fallbackRule) {
        chosenRule = fallbackRule;
        isFallback = true;
        notSelectedNote = `Категория «${categoryName}» не выбрана на месяц — `;
      } else {
        chosenRule = undefined;
        notSelectedNote = `Категория «${categoryName}» не выбрана на месяц в «Моих картах»`;
      }
    } else {
      chosenRule = directRule;
      isFallback = directRule.category_code === 'ALL_PURCHASES';
    }
  } else if (fallbackRule) {
    chosenRule = fallbackRule;
    isFallback = true;
  }

  // Step 2: Missing category and no fallback
  if (!chosenRule) {
    return {
      card_id: card.id,
      card_slug: card.slug,
      card_name: card.name,
      bank_name: card.bank.name,
      bank_slug: card.bank.slug,
      bank_accent: card.bank.accent_color,
      reward_label: card.reward_label,
      is_cash_rub: card.is_cash_rub,
      cashback_rub: '0',
      applied_rate_percent: '0.00',
      is_fallback_rate: false,
      is_limit_capped: false,
      is_user_card: isUserCard,
      remaining_limit_rub: '0.00',
      monthly_limit_rub: '0.00',
      valid_until: null,
      explanation: notSelectedNote || `По категории «${categoryName}» нет кэшбэка, а базовой ставки нет`,
      reason_code: notSelectedNote ? 'CATEGORY_NOT_SELECTED' : 'CATEGORY_NOT_SUPPORTED',
      apply_url: card.apply_url,
    };
  }

  const hasUnlimitedLimit = chosenRule.monthly_limit_rub === null;
  const monthlyLimitCents =
    chosenRule.monthly_limit_rub !== null
      ? parseDecimalToCents(chosenRule.monthly_limit_rub)
      : null;
  const usedCents =
    isUserCard && userCard ? parseDecimalToCents(userCard.used_cashback_rub) : 0n;
  const remainingCents =
    monthlyLimitCents === null
      ? null
      : scope === 'my_cards' || isUserCard
        ? monthlyLimitCents > usedCents
          ? monthlyLimitCents - usedCents
          : 0n
        : monthlyLimitCents;

  // Step 3: Minimum purchase threshold
  const minPurchaseCents = parseDecimalToCents(chosenRule.min_purchase_rub);
  if (amountRubCents < minPurchaseCents) {
    return {
      card_id: card.id,
      card_slug: card.slug,
      card_name: card.name,
      bank_name: card.bank.name,
      bank_slug: card.bank.slug,
      bank_accent: card.bank.accent_color,
      reward_label: card.reward_label,
      is_cash_rub: card.is_cash_rub,
      cashback_rub: '0',
      applied_rate_percent: chosenRule.rate_percent,
      is_fallback_rate: isFallback,
      is_limit_capped: false,
      is_user_card: isUserCard,
      remaining_limit_rub:
        remainingCents === null ? null : formatCentsToDecimal(remainingCents),
      monthly_limit_rub: chosenRule.monthly_limit_rub,
      valid_until: chosenRule.valid_to,
      explanation: `Минимальная сумма покупки для начисления — ${formatCentsToDecimal(minPurchaseCents).replace('.00', '')} ₽`,
      reason_code: 'MIN_PURCHASE_NOT_MET',
      apply_url: card.apply_url,
    };
  }

  // Step 4: Exact integer arithmetic + FLOOR_RUB
  const rateBp = parseDecimalToCents(chosenRule.rate_percent);
  const roundedCashbackRub = (amountRubCents * rateBp) / 1_000_000n;
  const remainingWholeRub =
    remainingCents === null ? null : remainingCents / 100n;

  // Step 5: Monthly limit cap
  let finalCashbackRub = roundedCashbackRub;
  let isLimitCapped = false;
  if (remainingWholeRub !== null && roundedCashbackRub > remainingWholeRub) {
    finalCashbackRub = remainingWholeRub;
    isLimitCapped = true;
  }

  let reasonCode: ReasonCode = 'OK';
  if (remainingWholeRub === 0n && roundedCashbackRub > 0n) {
    reasonCode = 'LIMIT_EXHAUSTED';
  } else if (isLimitCapped) {
    reasonCode = 'LIMIT_CAPPED';
  } else if (isFallback) {
    reasonCode = 'FALLBACK_ALL_PURCHASES';
  }

  const cashStr = finalCashbackRub.toString();
  let explanation = isFallback
    ? `${notSelectedNote}начислится ${cashStr} ₽ по базовой ставке`
    : `Начислится ${cashStr} ₽ в категории «${categoryName}»`;

  if (remainingWholeRub === 0n && roundedCashbackRub > 0n) {
    explanation = `Месячный лимит кэшбэка исчерпан — начислится 0 ₽`;
  } else if (isLimitCapped && remainingWholeRub !== null) {
    explanation = `Начислится ${cashStr} ₽ вместо ${roundedCashbackRub.toString()} ₽ — остаток месячного лимита`;
  } else if (hasUnlimitedLimit) {
    explanation = `Начислится ${cashStr} ₽ без ограничений по месячному лимиту`;
  }

  return {
    card_id: card.id,
    card_slug: card.slug,
    card_name: card.name,
    bank_name: card.bank.name,
    bank_slug: card.bank.slug,
    bank_accent: card.bank.accent_color,
    reward_label: card.reward_label,
    is_cash_rub: card.is_cash_rub,
    cashback_rub: finalCashbackRub.toString(),
    applied_rate_percent: chosenRule.rate_percent,
    is_fallback_rate: isFallback,
    is_limit_capped: isLimitCapped,
    is_user_card: isUserCard,
    remaining_limit_rub:
      remainingCents === null ? null : formatCentsToDecimal(remainingCents),
    monthly_limit_rub: chosenRule.monthly_limit_rub,
    valid_until: chosenRule.valid_to,
    explanation,
    reason_code: reasonCode,
    apply_url: card.apply_url,
  };
}

/**
 * Deterministic 5-level tie-breaker from Section 5.2:
 * 1. final_cashback_rub DESC
 * 2. is_user_card DESC
 * 3. remaining_limit_rub DESC
 * 4. rate_percent DESC
 * 5. card_slug ASC
 */
function sortRecommendations(
  items: Omit<RecommendationItem, 'rank'>[]
): RecommendationItem[] {
  const sorted = [...items].sort((a, b) => {
    const cashDiff = BigInt(b.cashback_rub) - BigInt(a.cashback_rub);
    if (cashDiff !== 0n) return cashDiff > 0n ? 1 : -1;

    if (a.is_user_card !== b.is_user_card) {
      return b.is_user_card ? 1 : -1;
    }

    if (a.remaining_limit_rub !== b.remaining_limit_rub) {
      if (a.remaining_limit_rub === null) return -1;
      if (b.remaining_limit_rub === null) return 1;
      const remDiff =
        parseDecimalToCents(b.remaining_limit_rub) -
        parseDecimalToCents(a.remaining_limit_rub);
      if (remDiff !== 0n) return remDiff > 0n ? 1 : -1;
    }

    const rateDiff =
      parseDecimalToCents(b.applied_rate_percent) -
      parseDecimalToCents(a.applied_rate_percent);
    if (rateDiff !== 0n) return rateDiff > 0n ? 1 : -1;

    return a.card_slug.localeCompare(b.card_slug);
  });

  return sorted.map((item, idx) => ({
    ...item,
    rank: idx + 1,
  }));
}

export const mockApi = {
  async getCategories(): Promise<Category[]> {
    return SEED_CATEGORIES;
  },

  async getCards(params?: {
    category_code?: string;
    bank_slug?: string;
    search?: string;
  }): Promise<CardSummary[]> {
    const today = getCurrentDateIso();
    let list = SEED_CARDS.filter((c) => c.is_active).map((seed) =>
      buildCardDetail(seed, today)
    );

    if (params?.bank_slug) {
      list = list.filter((c) => c.bank.slug === params.bank_slug);
    }
    if (params?.category_code) {
      list = list.filter((c) =>
        c.rules.some((r) => r.category_code === params.category_code)
      );
    }
    if (params?.search) {
      const q = params.search.trim().toLowerCase();
      list = list.filter(
        (c) =>
          c.name.toLowerCase().includes(q) ||
          c.bank.name.toLowerCase().includes(q)
      );
    }
    return list;
  },

  async getCardDetail(cardId: string): Promise<CardDetail> {
    const today = getCurrentDateIso();
    const seed = SEED_CARDS.find((c) => c.id === cardId || c.slug === cardId);
    if (!seed) {
      throw new Error(`Карта ${cardId} не найдена`);
    }
    return buildCardDetail(seed, today);
  },

  async getMyCards(): Promise<UserCard[]> {
    getOrCreateSessionToken();
    const today = getCurrentDateIso();
    const stored = loadStoredUserCards();
    return stored
      .map((uc) => {
        const seed = SEED_CARDS.find((c) => c.id === uc.card_id);
        if (!seed) return null;
        return {
          id: uc.id,
          card_id: uc.card_id,
          card: buildCardDetail(seed, today),
          custom_label: uc.custom_label,
          selected_category_codes: uc.selected_category_codes,
          used_cashback_rub: uc.used_cashback_rub,
          period_ym: uc.period_ym,
        };
      })
      .filter((x): x is UserCard => x !== null);
  },

  async addMyCard(cardId: string): Promise<UserCard[]> {
    getOrCreateSessionToken();
    const stored = loadStoredUserCards();
    if (!stored.some((uc) => uc.card_id === cardId)) {
      const today = getCurrentDateIso();
      const seed = SEED_CARDS.find((c) => c.id === cardId);
      if (!seed) throw new Error('Карта не найдена');
      const detail = buildCardDetail(seed, today);
      const defaultSelected = detail.requires_category_selection
        ? detail.rules
            .filter((r) => r.requires_monthly_selection)
            .slice(0, detail.max_selected_categories)
            .map((r) => r.category_code)
        : [];
      stored.push({
        id: `uc-${Date.now()}`,
        card_id: cardId,
        custom_label: null,
        selected_category_codes: defaultSelected,
        used_cashback_rub: '0.00',
        period_ym: getCurrentPeriodYm(),
      });
      saveStoredUserCards(stored);
    }
    return this.getMyCards();
  },

  async removeMyCard(userCardIdOrCardId: string): Promise<UserCard[]> {
    const stored = loadStoredUserCards().filter(
      (uc) => uc.id !== userCardIdOrCardId && uc.card_id !== userCardIdOrCardId
    );
    saveStoredUserCards(stored);
    return this.getMyCards();
  },

  async updateMyCardCategories(
    userCardId: string,
    selectedCategoryCodes: string[]
  ): Promise<UserCard[]> {
    const stored = loadStoredUserCards().map((uc) =>
      uc.id === userCardId
        ? { ...uc, selected_category_codes: selectedCategoryCodes }
        : uc
    );
    saveStoredUserCards(stored);
    return this.getMyCards();
  },

  async updateMyCardLimit(
    userCardId: string,
    usedCashbackRub: string
  ): Promise<UserCard[]> {
    const cents = parseDecimalToCents(usedCashbackRub);
    const normalized = formatCentsToDecimal(cents < 0n ? 0n : cents);
    const stored = loadStoredUserCards().map((uc) =>
      uc.id === userCardId ? { ...uc, used_cashback_rub: normalized } : uc
    );
    saveStoredUserCards(stored);
    return this.getMyCards();
  },

  async getRecommendations(
    req: RecommendationRequest
  ): Promise<RecommendationResponse> {
    const today = getCurrentDateIso();
    const amountCents = parseDecimalToCents(req.amount_rub);
    const storedUserCards = loadStoredUserCards();
    const userCardMap = new Map(storedUserCards.map((uc) => [uc.card_id, uc]));

    const allCardDetails = SEED_CARDS.filter((c) => c.is_active).map((seed) =>
      buildCardDetail(seed, today)
    );

    const targetCards =
      req.scope === 'my_cards'
        ? allCardDetails.filter((c) => userCardMap.has(c.id))
        : allCardDetails;

    const calculated = targetCards.map((card) =>
      calculateCardRecommendation(
        card,
        req.category_code,
        amountCents,
        userCardMap.get(card.id),
        req.scope
      )
    );

    const ranked = sortRecommendations(calculated);

    // Non-intrusive upsell block when viewing "Мои карты", strictly isolated from ranking
    let betterCatalogOffer: BetterCatalogOffer | null = null;
    if (req.scope === 'my_cards') {
      const nonUserCards = allCardDetails.filter((c) => !userCardMap.has(c.id));
      if (nonUserCards.length > 0) {
        const catalogCalculated = sortRecommendations(
          nonUserCards.map((card) =>
            calculateCardRecommendation(
              card,
              req.category_code,
              amountCents,
              undefined,
              'all'
            )
          )
        );
        const bestCatalog = catalogCalculated[0];
        const bestUserCashback = ranked[0] ? BigInt(ranked[0].cashback_rub) : 0n;
        const bestCatalogCashback = bestCatalog
          ? BigInt(bestCatalog.cashback_rub)
          : 0n;
        if (bestCatalog && bestCatalogCashback > bestUserCashback) {
          betterCatalogOffer = {
            card_id: bestCatalog.card_id,
            card_name: bestCatalog.card_name,
            bank_name: bestCatalog.bank_name,
            cashback_rub: bestCatalog.cashback_rub,
            delta_rub: (bestCatalogCashback - bestUserCashback).toString(),
            applied_rate_percent: bestCatalog.applied_rate_percent,
            apply_url: bestCatalog.apply_url,
          };
        }
      }
    }

    return {
      query: {
        category: req.category_code,
        amount_rub: formatCentsToDecimal(amountCents),
        scope: req.scope,
      },
      top_3: ranked.slice(0, 3),
      all_results: ranked,
      better_catalog_offer: betterCatalogOffer,
      applied_rounding: 'FLOOR_RUB',
      calculated_at: new Date().toISOString(),
    };
  },

  async getStats(): Promise<MonthlyStatsResponse> {
    const periodYm = getCurrentPeriodYm();
    const purchases = loadStoredPurchases().filter((p) =>
      p.created_at.startsWith(periodYm)
    );
    const totalCashback = purchases.reduce(
      (acc, p) => acc + parseDecimalToCents(p.cashback_rub),
      0n
    );
    const totalSpent = purchases.reduce(
      (acc, p) => acc + parseDecimalToCents(p.amount_rub),
      0n
    );
    return {
      period_ym: periodYm,
      total_cashback_rub: formatCentsToDecimal(totalCashback),
      total_spent_rub: formatCentsToDecimal(totalSpent),
      purchases_count: purchases.length,
      recent_purchases: purchases.slice(0, 10),
    };
  },

  async recordPurchase(input: {
    card_id: string;
    category_code: string;
    amount_rub: string;
    cashback_rub: string;
  }): Promise<MonthlyStatsResponse> {
    const card = SEED_CARDS.find((c) => c.id === input.card_id);
    const bank = card ? getBankById(card.bank_id) : null;
    const cat = SEED_CATEGORIES.find((c) => c.code === input.category_code);

    const entry: PurchaseStatEntry = {
      id: `stat-${Date.now()}`,
      card_id: input.card_id,
      card_name: card ? card.name : input.card_id,
      bank_name: bank ? bank.name : 'Банк',
      category_code: input.category_code,
      category_name: cat ? cat.name : input.category_code,
      amount_rub: formatCentsToDecimal(parseDecimalToCents(input.amount_rub)),
      cashback_rub: formatCentsToDecimal(parseDecimalToCents(input.cashback_rub)),
      created_at: new Date().toISOString(),
    };

    const purchases = [entry, ...loadStoredPurchases()];
    saveStoredPurchases(purchases);

    // Also increment used_cashback_rub if this card is in "Мои карты"
    const storedCards = loadStoredUserCards();
    const targetUserCard = storedCards.find((uc) => uc.card_id === input.card_id);
    if (targetUserCard) {
      const updatedCents =
        parseDecimalToCents(targetUserCard.used_cashback_rub) +
        parseDecimalToCents(input.cashback_rub);
      await this.updateMyCardLimit(
        targetUserCard.id,
        formatCentsToDecimal(updatedCents)
      );
    }

    return this.getStats();
  },

  async getMe(): Promise<Account | null> {
    const email = localStorage.getItem(STORAGE_KEYS.ACCOUNT_EMAIL);
    if (!email) return null;
    return { id: 'mock-user', email, created_at: new Date().toISOString() };
  },

  async register(email: string, _password: string): Promise<Account> {
    const clean = email.trim().toLowerCase();
    localStorage.setItem(STORAGE_KEYS.ACCOUNT_EMAIL, clean);
    return { id: 'mock-user', email: clean, created_at: new Date().toISOString() };
  },

  async login(email: string, _password: string): Promise<Account> {
    const clean = email.trim().toLowerCase();
    localStorage.setItem(STORAGE_KEYS.ACCOUNT_EMAIL, clean);
    return { id: 'mock-user', email: clean, created_at: new Date().toISOString() };
  },

  async logout(): Promise<void> {
    localStorage.removeItem(STORAGE_KEYS.ACCOUNT_EMAIL);
    rotateSessionToken();
  },
};
