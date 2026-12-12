export interface CardCoverInfo {
  src: string;
  fallbackBg: string;
}

const BY_CARD_SLUG: Record<string, CardCoverInfo> = {
  'apelsinovaya-x5': {
    src: '/cards/apelsin.webp',
    fallbackBg: 'linear-gradient(135deg, #ff7b00, #ff4d00)',
  },
  'ozon-karta': {
    src: '/cards/ozon.webp',
    fallbackBg: 'linear-gradient(135deg, #005bff, #0038b8)',
  },
  'tbank-black': {
    src: '/cards/tbank.webp',
    fallbackBg: 'linear-gradient(135deg, #1f2937, #111827)',
  },
  'alfa-karta': {
    src: '/cards/alfa.png',
    fallbackBg: 'linear-gradient(135deg, #ef3124, #b91c1c)',
  },
  'yandex-pay': {
    src: '/cards/yandex.webp',
    fallbackBg: 'linear-gradient(135deg, #f3f4f6, #e5e7eb)',
  },
  sberkarta: {
    src: '/cards/sber.webp',
    fallbackBg: 'linear-gradient(135deg, #21a038, #0f7625)',
  },
  'vtb-karta': {
    src: '/cards/vtb.webp',
    fallbackBg: 'linear-gradient(135deg, #009fdf, #0050b3)',
  },
  'wb-bank-card': {
    src: '/cards/wb.jpg',
    fallbackBg: 'linear-gradient(135deg, #a855f7, #ec4899)',
  },
  'gazprom-umnaya': {
    src: '/cards/gazprom.webp',
    fallbackBg: 'linear-gradient(135deg, #1d4ed8, #1e3a8a)',
  },
  'mts-dengi': {
    src: '/cards/mts.webp',
    fallbackBg: 'linear-gradient(135deg, #818cf8, #6366f1)',
  },
  'raiffeisen-cashback': {
    src: '/cards/raif.webp',
    fallbackBg: 'linear-gradient(135deg, #facc15, #18181b)',
  },
  'sovcom-halva': {
    src: '/cards/halva.webp',
    fallbackBg: 'linear-gradient(135deg, #f8fafc, #e2e8f0)',
  },
};

const BY_BANK_SLUG: Record<string, CardCoverInfo> = {
  't-bank': BY_CARD_SLUG['tbank-black'],
  alfa: BY_CARD_SLUG['alfa-karta'],
  sber: BY_CARD_SLUG['sberkarta'],
  vtb: BY_CARD_SLUG['vtb-karta'],
  ozon: BY_CARD_SLUG['ozon-karta'],
  yandex: BY_CARD_SLUG['yandex-pay'],
  wb: BY_CARD_SLUG['wb-bank-card'],
  gazprombank: BY_CARD_SLUG['gazprom-umnaya'],
  mts: BY_CARD_SLUG['mts-dengi'],
  raiffeisen: BY_CARD_SLUG['raiffeisen-cashback'],
  sovcombank: BY_CARD_SLUG['sovcom-halva'],
};

const BY_NAME_PART: Array<[RegExp, CardCoverInfo]> = [
  [/апельсин/i, BY_CARD_SLUG['apelsinovaya-x5']],
  [/ozon/i, BY_CARD_SLUG['ozon-karta']],
  [/t-bank|тинькофф|black/i, BY_CARD_SLUG['tbank-black']],
  [/альфа/i, BY_CARD_SLUG['alfa-karta']],
  [/яндекс|пэй/i, BY_CARD_SLUG['yandex-pay']],
  [/сбер/i, BY_CARD_SLUG['sberkarta']],
  [/втб/i, BY_CARD_SLUG['vtb-karta']],
  [/wb|wildberries/i, BY_CARD_SLUG['wb-bank-card']],
  [/газпром/i, BY_CARD_SLUG['gazprom-umnaya']],
  [/мтс/i, BY_CARD_SLUG['mts-dengi']],
  [/райффайзен/i, BY_CARD_SLUG['raiffeisen-cashback']],
  [/халва|совком/i, BY_CARD_SLUG['sovcom-halva']],
];

export function getCardCover(params: {
  slug?: string;
  bankSlug?: string;
  cardName?: string;
  bankName?: string;
}): CardCoverInfo | null {
  if (params.slug && BY_CARD_SLUG[params.slug]) {
    return BY_CARD_SLUG[params.slug];
  }
  if (params.cardName) {
    for (const [rx, info] of BY_NAME_PART) {
      if (rx.test(params.cardName)) return info;
    }
  }
  if (params.bankSlug && BY_BANK_SLUG[params.bankSlug]) {
    return BY_BANK_SLUG[params.bankSlug];
  }
  if (params.bankName) {
    for (const [rx, info] of BY_NAME_PART) {
      if (rx.test(params.bankName)) return info;
    }
  }
  return null;
}
