import type { Bank, CashbackRule, Category } from '../types/api';

export interface SeedCard {
  id: string;
  slug: string;
  name: string;
  bank_id: string;
  apply_url: string;
  is_active: boolean;
  requires_category_selection: boolean;
  max_selected_categories: number;
  reward_label: string;
  is_cash_rub: boolean;
  highlights: string;
  caveats: string[];
}

export const SEED_BANKS: Bank[] = [
  { id: 'bank-t', slug: 't-bank', name: 'Т-Банк', accent_color: '#f5c518' },
  { id: 'bank-alfa', slug: 'alfa', name: 'Альфа-Банк', accent_color: '#ef3124' },
  { id: 'bank-sber', slug: 'sber', name: 'СберБанк', accent_color: '#21a038' },
  { id: 'bank-vtb', slug: 'vtb', name: 'ВТБ', accent_color: '#009fdf' },
  { id: 'bank-ozon', slug: 'ozon', name: 'Ozon Банк', accent_color: '#005bff' },
  { id: 'bank-yandex', slug: 'yandex', name: 'Яндекс Банк', accent_color: '#fc3f1d' },
  { id: 'bank-wb', slug: 'wb', name: 'WB Банк', accent_color: '#cb11ab' },
  { id: 'bank-gpb', slug: 'gazprombank', name: 'Газпромбанк', accent_color: '#1e3a8a' },
  { id: 'bank-mts', slug: 'mts', name: 'МТС Банк', accent_color: '#e30611' },
  { id: 'bank-raif', slug: 'raiffeisen', name: 'Райффайзенбанк', accent_color: '#fee600' },
  { id: 'bank-sovcom', slug: 'sovcombank', name: 'Совкомбанк', accent_color: '#2563eb' },
];

export const SEED_CATEGORIES: Category[] = [
  { id: 'cat-super', code: 'SUPERMARKETS', name: 'Супермаркеты', icon: 'shopping-cart', is_fallback: false },
  { id: 'cat-cafe', code: 'CAFE', name: 'Кафе и рестораны', icon: 'utensils', is_fallback: false },
  { id: 'cat-taxi', code: 'TAXI', name: 'Такси и транспорт', icon: 'car', is_fallback: false },
  { id: 'cat-fuel', code: 'FUEL', name: 'АЗС и топливо', icon: 'fuel', is_fallback: false },
  { id: 'cat-pharmacy', code: 'PHARMACY', name: 'Аптеки', icon: 'pill', is_fallback: false },
  { id: 'cat-market', code: 'MARKETPLACES', name: 'Маркетплейсы', icon: 'shopping-cart', is_fallback: false },
  { id: 'cat-electronics', code: 'ELECTRONICS', name: 'Электроника', icon: 'cpu', is_fallback: false },
  { id: 'cat-clothing', code: 'CLOTHING', name: 'Одежда и обувь', icon: 'shirt', is_fallback: false },
  { id: 'cat-travel', code: 'TRAVEL', name: 'Путешествия', icon: 'plane', is_fallback: false },
  { id: 'cat-all', code: 'ALL_PURCHASES', name: 'Все покупки', icon: 'sparkles', is_fallback: true },
];

export const SEED_CARDS: SeedCard[] = [
  {
    id: 'card-apelsin',
    slug: 'apelsinovaya-x5',
    name: 'Апельсиновая карта (X5)',
    bank_id: 'bank-alfa',
    apply_url: 'https://alfabank.ru/everyday/debit-cards/apelsinovaya/',
    is_active: true,
    requires_category_selection: true,
    max_selected_categories: 3,
    reward_label: 'Баллы «Апельсинки» (10 = 1 ₽)',
    is_cash_rub: false,
    highlights: '7% в Пятёрочке и Перекрёстке (до 11% с «Пакетом») + 3 категории на выбор.',
    caveats: [
      '7% действует только на товары без жёлтых/акционных ценников в Пятёрочке и Перекрёстке',
      'Минимальный чек — от 100 ₽, сумма для расчёта округляется кратно 100 ₽',
      'Общий лимит: 50 000 баллов (5 000 ₽) в месяц; баллы списываются до 100% чека в X5',
    ],
  },
  {
    id: 'card-ozon',
    slug: 'ozon-karta',
    name: 'Ozon Карта',
    bank_id: 'bank-ozon',
    apply_url: 'https://finance.ozon.ru/',
    is_active: true,
    requires_category_selection: true,
    max_selected_categories: 4,
    reward_label: 'Рубли',
    is_cash_rub: true,
    highlights: '4 категории до 25% вне Ozon + 1% на всё, скидка до 30% на самом Ozon.',
    caveats: [
      'На самом Ozon кэшбэк рублями не начисляется — вместо него действует «спеццена по Ozon Карте»',
      'Лимит: до 1 500 ₽ в рамках одной повышенной категории и до 3 000 ₽ суммарно в месяц',
      'С подпиской Ozon Premium можно выбрать 5 категорий вместо 4',
    ],
  },
  {
    id: 'card-tbank-black',
    slug: 'tbank-black',
    name: 'T-Bank Black',
    bank_id: 'bank-t',
    apply_url: 'https://www.tbank.ru/cards/debit-cards/tinkoff-black/',
    is_active: true,
    requires_category_selection: true,
    max_selected_categories: 4,
    reward_label: 'Рубли',
    is_cash_rub: true,
    highlights: '4 категории на выбор до 15% + партнёрские предложения и 1% на всё.',
    caveats: [
      'Базовый лимит кэшбэка — 3 000 ₽/мес (5 000 ₽ с T-Bank Pro, 30 000 ₽ с Premium)',
      'Выплата реальными рублями на счёт в расчётную дату',
      'Округление кэшбэка вниз до целого рубля с каждой покупки от 100 ₽',
    ],
  },
  {
    id: 'card-alfa-card',
    slug: 'alfa-karta',
    name: 'Альфа-Карта',
    bank_id: 'bank-alfa',
    apply_url: 'https://alfabank.ru/everyday/debit-cards/alfacard/',
    is_active: true,
    requires_category_selection: true,
    max_selected_categories: 3,
    reward_label: 'Рубли',
    is_cash_rub: true,
    highlights: '3 категории до 5–30% + Барабан суперкэшбэка, лимит 5 000 ₽/мес.',
    caveats: [
      'С подпиской Альфа-Смарт доступно 4 категории вместо 3',
      'Стандартный лимит — 5 000 ₽/мес (15 000 ₽ с Alfa Only)',
      'Округление кэшбэка вниз до целого рубля с каждой покупки',
    ],
  },
  {
    id: 'card-yandex-pay',
    slug: 'yandex-pay',
    name: 'Карта Пэй (Яндекс)',
    bank_id: 'bank-yandex',
    apply_url: 'https://bank.yandex.ru/pay',
    is_active: true,
    requires_category_selection: true,
    max_selected_categories: 5,
    reward_label: 'Баллы Плюса (1 = 1 ₽)',
    is_cash_rub: false,
    highlights: 'До 5 категорий в месяц (Такси, Кафе, Маркетплейсы, Одежда) + до 25% по СБП-акциям.',
    caveats: [
      'Для начисления и списания баллов нужна активная подписка Яндекс Плюс',
      'Баллы не выводятся на счёт, но списываются 1:1 в Яндекс Такси, Маркете, Еде и Лавке',
      'Средний базовый лимит — 2 000–10 000 баллов в месяц в зависимости от уровня/опций',
    ],
  },
  {
    id: 'card-sberkarta',
    slug: 'sberkarta',
    name: 'СберКарта',
    bank_id: 'bank-sber',
    apply_url: 'https://www.sberbank.ru/ru/person/bank_cards/debit/sberkarta',
    is_active: true,
    requires_category_selection: true,
    max_selected_categories: 3,
    reward_label: 'СберСпасибо',
    is_cash_rub: false,
    highlights: 'До 3 категорий до 5–10% + повышенные начисления у партнёров экосистемы Сбера.',
    caveats: [
      'Начисляются бонусы «СберСпасибо» (1:1 у партнёров; обмен в рубли ~0,5 ₽ за бонус)',
      'Базовый лимит — 2 000–3 000 бонусов/мес (выше со СберПрайм)',
      'Набор категорий и лимиты зависят от уровня в программе лояльности',
    ],
  },
  {
    id: 'card-vtb-life',
    slug: 'vtb-karta',
    name: 'Дебетовая карта ВТБ',
    bank_id: 'bank-vtb',
    apply_url: 'https://www.vtb.ru/personal/karty/debetovye/karta-dlya-zhizni/',
    is_active: true,
    requires_category_selection: true,
    max_selected_categories: 3,
    reward_label: 'Рубли',
    is_cash_rub: true,
    highlights: '3 категории на выбор до 15% (до 5–8 с остатками) и выплата рублями.',
    caveats: [
      'Базовый лимит — 3 000 ₽/мес (30 000 ₽ с пакетом «Привилегия»)',
      'Дополнительные категории открываются при поддержании остатков на счетах («Расти с ВТБ»)',
    ],
  },
  {
    id: 'card-wb-bank',
    slug: 'wb-bank-card',
    name: 'Карта WB Банка',
    bank_id: 'bank-wb',
    apply_url: 'https://www.wildberries.ru/',
    is_active: true,
    requires_category_selection: true,
    max_selected_categories: 4,
    reward_label: 'Баллы «Ягодки» (на WB)',
    is_cash_rub: false,
    highlights: 'До 4 категорий до 10% при оплате картой, стикером или по QR вне Wildberries.',
    caveats: [
      'Начисляются баллы «Ягодки» (1 балл = 1 ₽ скидки только на Wildberries)',
      'Вывести баллы деньгами на счёт нельзя; срок жизни баллов — до 1 года',
      'Месячный лимит — 3 000 баллов',
    ],
  },
  {
    id: 'card-gazprom',
    slug: 'gazprom-umnaya',
    name: 'Умная карта «Мир»',
    bank_id: 'bank-gpb',
    apply_url: 'https://www.gazprombank.ru/personal/cards/',
    is_active: true,
    requires_category_selection: true,
    max_selected_categories: 5,
    reward_label: 'Баллы (компенсация 1:1)',
    is_cash_rub: false,
    highlights: '5 категорий (до 6–7 с подпиской) со ставкой 1%–6% от среднемесячного остатка.',
    caveats: [
      'При среднемесячном остатке < 10 000 ₽ кэшбэк не начисляется (1% от 10k, 3% от 30k, 4% от 60k, 6% от 120k ₽)',
      'В расчёте показана ставка 4% (ориентир для остатка от 60 000 ₽)',
      'Лимит без подписки — 5 000 баллов/мес (до 10 000 при остатке от 120 000 ₽)',
    ],
  },
  {
    id: 'card-mts-dengi',
    slug: 'mts-dengi',
    name: 'МТС Деньги',
    bank_id: 'bank-mts',
    apply_url: 'https://www.mtsbank.ru/chastnim-licam/karti/mts-dengi/',
    is_active: true,
    requires_category_selection: true,
    max_selected_categories: 5,
    reward_label: 'МТС Cashback (баллы)',
    is_cash_rub: false,
    highlights: '5 категорий на выбор до 5–25% + высокий месячный лимит 10 000 баллов.',
    caveats: [
      'Баллами можно компенсировать покупки по карте, оплачивать связь МТС и каршеринг',
      'Максимальный суммарный лимит — 10 000 баллов в месяц',
    ],
  },
  {
    id: 'card-raif-cashback',
    slug: 'raiffeisen-cashback',
    name: 'Кэшбэк-карта',
    bank_id: 'bank-raif',
    apply_url: 'https://www.raiffeisen.ru/retail/cards/debit/cashback-card/',
    is_active: true,
    requires_category_selection: false,
    max_selected_categories: 0,
    reward_label: 'Рубли',
    is_cash_rub: true,
    highlights: 'Фиксированные 1,5% рублями на все покупки без выбора категорий и без лимита.',
    caveats: [
      'Максимальная сумма кэшбэка в месяц не ограничена',
      'Не начисляется за переводы, ЖКХ, мобильную связь, штрафы и оплату по QR-коду СБП',
    ],
  },
  {
    id: 'card-halva',
    slug: 'sovcom-halva',
    name: 'Халва (своими средствами)',
    bank_id: 'bank-sovcom',
    apply_url: 'https://halvacard.ru/',
    is_active: true,
    requires_category_selection: false,
    max_selected_categories: 0,
    reward_label: 'Баллы (1 = 1 ₽)',
    is_cash_rub: false,
    highlights: 'До 5–10% у партнёров при оплате Pay/онлайн и чеке от 10 000 ₽; 1–2% вне сети.',
    caveats: [
      'Без подписки «Халва.Десятка» лимит 3 000 баллов/мес (с подпиской — 5 000 баллов и удвоенные ставки)',
      'Повышенная ставка 5–10% действует только в магазинах-партнёрах при оплате телефоном/онлайн',
    ],
  },
];

function makeRule(
  id: string,
  card_id: string,
  category_code: string,
  rate_percent: string,
  monthly_limit_rub: string | null,
  min_purchase_rub: string,
  valid_from: string,
  valid_to: string | null,
  requires_monthly_selection = false
): CashbackRule {
  const cat = SEED_CATEGORIES.find((c) => c.code === category_code);
  return {
    id,
    card_id,
    category_code,
    category_name: cat ? cat.name : category_code,
    rate_percent,
    monthly_limit_rub,
    min_purchase_rub,
    rounding_mode: 'FLOOR_RUB',
    valid_from,
    valid_to,
    requires_monthly_selection,
    rule_hash: `sha256_${card_id}_${category_code}_${valid_from}`,
  };
}

export const SEED_RULES: CashbackRule[] = [
  // 1. Апельсиновая карта (Альфа-Банк × X5)
  makeRule('ap-1', 'card-apelsin', 'SUPERMARKETS', '7.00', '5000.00', '100.00', '2026-11-01', '2026-12-01', false),
  makeRule('ap-2', 'card-apelsin', 'CAFE', '5.00', '5000.00', '100.00', '2026-11-01', '2026-12-01', true),
  makeRule('ap-3', 'card-apelsin', 'PHARMACY', '5.00', '5000.00', '100.00', '2026-11-01', '2026-12-01', true),
  makeRule('ap-4', 'card-apelsin', 'FUEL', '5.00', '5000.00', '100.00', '2026-11-01', '2026-12-01', true),
  makeRule('ap-5', 'card-apelsin', 'ALL_PURCHASES', '1.00', '5000.00', '100.00', '2026-01-01', null, false),

  // 2. Ozon Карта (лимит на категорию 1 500 ₽, общий 3 000 ₽)
  makeRule('oz-1', 'card-ozon', 'CAFE', '5.00', '1500.00', '100.00', '2026-11-01', '2026-12-01', true),
  makeRule('oz-2', 'card-ozon', 'CLOTHING', '5.00', '1500.00', '100.00', '2026-11-01', '2026-12-01', true),
  makeRule('oz-3', 'card-ozon', 'ELECTRONICS', '5.00', '1500.00', '100.00', '2026-11-01', '2026-12-01', true),
  makeRule('oz-4', 'card-ozon', 'SUPERMARKETS', '5.00', '1500.00', '100.00', '2026-11-01', '2026-12-01', true),
  makeRule('oz-5', 'card-ozon', 'TAXI', '5.00', '1500.00', '100.00', '2026-11-01', '2026-12-01', true),
  makeRule('oz-6', 'card-ozon', 'ALL_PURCHASES', '1.00', '3000.00', '100.00', '2026-01-01', null, false),

  // 3. T-Bank Black
  makeRule('tb-1', 'card-tbank-black', 'SUPERMARKETS', '5.00', '3000.00', '100.00', '2026-11-01', '2026-12-01', true),
  makeRule('tb-2', 'card-tbank-black', 'CAFE', '5.00', '3000.00', '100.00', '2026-11-01', '2026-12-01', true),
  makeRule('tb-3', 'card-tbank-black', 'TAXI', '5.00', '3000.00', '100.00', '2026-11-01', '2026-12-01', true),
  makeRule('tb-4', 'card-tbank-black', 'PHARMACY', '5.00', '3000.00', '100.00', '2026-11-01', '2026-12-01', true),
  makeRule('tb-5', 'card-tbank-black', 'TRAVEL', '7.00', '3000.00', '500.00', '2026-11-01', '2026-12-01', false),
  makeRule('tb-6', 'card-tbank-black', 'ALL_PURCHASES', '1.00', '3000.00', '100.00', '2026-01-01', null, false),
  // Пример архивного правила (SCD Type 2) — исключается движком
  makeRule('tb-old', 'card-tbank-black', 'SUPERMARKETS', '10.00', '3000.00', '100.00', '2026-10-01', '2026-11-01', true),

  // 4. Альфа-Карта
  makeRule('al-1', 'card-alfa-card', 'SUPERMARKETS', '5.00', '5000.00', '100.00', '2026-11-01', '2026-12-01', true),
  makeRule('al-2', 'card-alfa-card', 'CLOTHING', '5.00', '5000.00', '100.00', '2026-11-01', '2026-12-01', true),
  makeRule('al-3', 'card-alfa-card', 'FUEL', '5.00', '5000.00', '100.00', '2026-11-01', '2026-12-01', true),
  makeRule('al-4', 'card-alfa-card', 'ELECTRONICS', '5.00', '5000.00', '100.00', '2026-11-01', '2026-12-01', true),
  makeRule('al-5', 'card-alfa-card', 'ALL_PURCHASES', '1.00', '5000.00', '100.00', '2026-01-01', null, false),

  // 5. Карта Пэй (Яндекс)
  makeRule('yp-1', 'card-yandex-pay', 'TAXI', '10.00', '5000.00', '100.00', '2026-11-01', '2026-12-01', true),
  makeRule('yp-2', 'card-yandex-pay', 'MARKETPLACES', '5.00', '5000.00', '100.00', '2026-11-01', '2026-12-01', true),
  makeRule('yp-3', 'card-yandex-pay', 'CAFE', '5.00', '5000.00', '100.00', '2026-11-01', '2026-12-01', true),
  makeRule('yp-4', 'card-yandex-pay', 'SUPERMARKETS', '3.00', '5000.00', '100.00', '2026-11-01', '2026-12-01', true),
  makeRule('yp-5', 'card-yandex-pay', 'TRAVEL', '5.00', '5000.00', '500.00', '2026-11-01', '2026-12-01', true),
  makeRule('yp-6', 'card-yandex-pay', 'ALL_PURCHASES', '1.00', '5000.00', '100.00', '2026-01-01', null, false),

  // 6. СберКарта
  makeRule('sb-1', 'card-sberkarta', 'CAFE', '5.00', '3000.00', '100.00', '2026-11-01', '2026-12-01', true),
  makeRule('sb-2', 'card-sberkarta', 'FUEL', '5.00', '3000.00', '100.00', '2026-11-01', '2026-12-01', true),
  makeRule('sb-3', 'card-sberkarta', 'PHARMACY', '3.00', '3000.00', '100.00', '2026-11-01', '2026-12-01', true),
  makeRule('sb-4', 'card-sberkarta', 'SUPERMARKETS', '3.00', '3000.00', '100.00', '2026-11-01', '2026-12-01', true),
  makeRule('sb-5', 'card-sberkarta', 'ALL_PURCHASES', '1.00', '3000.00', '100.00', '2026-01-01', null, false),

  // 7. Дебетовая карта ВТБ
  makeRule('vtb-1', 'card-vtb-life', 'FUEL', '7.00', '3000.00', '100.00', '2026-11-01', '2026-12-01', true),
  makeRule('vtb-2', 'card-vtb-life', 'TAXI', '5.00', '3000.00', '100.00', '2026-11-01', '2026-12-01', true),
  makeRule('vtb-3', 'card-vtb-life', 'SUPERMARKETS', '3.00', '3000.00', '100.00', '2026-11-01', '2026-12-01', true),
  makeRule('vtb-4', 'card-vtb-life', 'PHARMACY', '5.00', '3000.00', '100.00', '2026-11-01', '2026-12-01', true),
  makeRule('vtb-5', 'card-vtb-life', 'ALL_PURCHASES', '1.00', '3000.00', '100.00', '2026-01-01', null, false),

  // 8. Карта WB Банка («Ягодки»)
  makeRule('wb-1', 'card-wb-bank', 'CLOTHING', '7.00', '3000.00', '100.00', '2026-11-01', '2026-12-01', true),
  makeRule('wb-2', 'card-wb-bank', 'SUPERMARKETS', '5.00', '3000.00', '100.00', '2026-11-01', '2026-12-01', true),
  makeRule('wb-3', 'card-wb-bank', 'CAFE', '5.00', '3000.00', '100.00', '2026-11-01', '2026-12-01', true),
  makeRule('wb-4', 'card-wb-bank', 'TAXI', '5.00', '3000.00', '100.00', '2026-11-01', '2026-12-01', true),
  makeRule('wb-5', 'card-wb-bank', 'ALL_PURCHASES', '1.00', '3000.00', '100.00', '2026-01-01', null, false),

  // 9. Газпромбанк Умная карта (ставка 4% — ориентир для остатка от 60k ₽)
  makeRule('gpb-1', 'card-gazprom', 'SUPERMARKETS', '4.00', '5000.00', '100.00', '2026-11-01', '2026-12-01', true),
  makeRule('gpb-2', 'card-gazprom', 'MARKETPLACES', '4.00', '5000.00', '100.00', '2026-11-01', '2026-12-01', true),
  makeRule('gpb-3', 'card-gazprom', 'CAFE', '4.00', '5000.00', '100.00', '2026-11-01', '2026-12-01', true),
  makeRule('gpb-4', 'card-gazprom', 'FUEL', '4.00', '5000.00', '100.00', '2026-11-01', '2026-12-01', true),
  makeRule('gpb-5', 'card-gazprom', 'TAXI', '4.00', '5000.00', '100.00', '2026-11-01', '2026-12-01', true),
  makeRule('gpb-6', 'card-gazprom', 'ALL_PURCHASES', '1.00', '5000.00', '100.00', '2026-01-01', null, false),

  // 10. МТС Деньги (лимит 10 000 баллов/мес)
  makeRule('mts-1', 'card-mts-dengi', 'SUPERMARKETS', '5.00', '10000.00', '100.00', '2026-11-01', '2026-12-01', true),
  makeRule('mts-2', 'card-mts-dengi', 'FUEL', '5.00', '10000.00', '100.00', '2026-11-01', '2026-12-01', true),
  makeRule('mts-3', 'card-mts-dengi', 'ELECTRONICS', '5.00', '10000.00', '500.00', '2026-11-01', '2026-12-01', true),
  makeRule('mts-4', 'card-mts-dengi', 'CAFE', '5.00', '10000.00', '100.00', '2026-11-01', '2026-12-01', true),
  makeRule('mts-5', 'card-mts-dengi', 'TAXI', '5.00', '10000.00', '100.00', '2026-11-01', '2026-12-01', true),
  makeRule('mts-6', 'card-mts-dengi', 'ALL_PURCHASES', '1.00', '10000.00', '100.00', '2026-01-01', null, false),

  // 11. Райффайзенбанк Кэшбэк-карта (1.5% на всё без лимита)
  makeRule('rf-1', 'card-raif-cashback', 'ALL_PURCHASES', '1.50', null, '0.00', '2026-01-01', null, false),

  // 12. Совкомбанк Халва (своими средствами, базово без подписки)
  makeRule('hv-1', 'card-halva', 'ELECTRONICS', '5.00', '3000.00', '10000.00', '2026-11-01', '2026-12-31', false),
  makeRule('hv-2', 'card-halva', 'CLOTHING', '5.00', '3000.00', '10000.00', '2026-11-01', '2026-12-31', false),
  makeRule('hv-3', 'card-halva', 'TAXI', '5.00', '3000.00', '100.00', '2026-11-01', '2026-12-31', false),
  makeRule('hv-4', 'card-halva', 'ALL_PURCHASES', '1.00', '3000.00', '0.00', '2026-01-01', null, false),
];

export interface InitialUserCardSeed {
  id: string;
  card_id: string;
  custom_label: string | null;
  selected_category_codes: string[];
  used_cashback_rub: string;
}

export const INITIAL_USER_CARDS: InitialUserCardSeed[] = [
  {
    id: 'uc-apelsin',
    card_id: 'card-apelsin',
    custom_label: 'Для Пятёрочки и Перекрёстка',
    selected_category_codes: ['CAFE', 'PHARMACY'],
    used_cashback_rub: '450.00',
  },
  {
    id: 'uc-tbank',
    card_id: 'card-tbank-black',
    custom_label: 'Основная дебетовая',
    selected_category_codes: ['SUPERMARKETS', 'CAFE', 'TAXI', 'PHARMACY'],
    used_cashback_rub: '300.00',
  },
  {
    id: 'uc-ozon',
    card_id: 'card-ozon',
    custom_label: 'Для Ozon и повышенных категорий',
    selected_category_codes: ['CAFE', 'CLOTHING', 'ELECTRONICS'],
    used_cashback_rub: '1420.00',
  },
  {
    id: 'uc-raif',
    card_id: 'card-raif-cashback',
    custom_label: 'На крупные покупки без лимита',
    selected_category_codes: [],
    used_cashback_rub: '0.00',
  },
];
