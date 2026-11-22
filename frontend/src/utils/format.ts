export function formatRub(value: string | number): string {
  const num = typeof value === 'string' ? Number(value) : value;
  if (!Number.isFinite(num)) return `${value} ₽`;
  const hasFraction = Math.abs(num % 1) > 0.001;
  return `${new Intl.NumberFormat('ru-RU', {
    minimumFractionDigits: hasFraction ? 2 : 0,
    maximumFractionDigits: 2,
  }).format(num)} ₽`;
}

export function formatPercent(value: string): string {
  const cleaned = value.replace(/\.00$/, '').replace(/(\.\d)0$/, '$1');
  return `${cleaned}%`;
}

export function formatDateRu(isoDate: string | null): string {
  if (!isoDate) return 'бессрочно';
  const parts = isoDate.split('-');
  if (parts.length !== 3) return isoDate;
  return `${parts[2]}.${parts[1]}.${parts[0]}`;
}

export function formatDateTimeRu(isoDateTime: string): string {
  const date = new Date(isoDateTime);
  if (Number.isNaN(date.getTime())) return isoDateTime;
  return new Intl.DateTimeFormat('ru-RU', {
    day: '2-digit',
    month: '2-digit',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  }).format(date);
}

export function formatShortDateTimeRu(isoDateTime: string): string {
  const date = new Date(isoDateTime);
  if (Number.isNaN(date.getTime())) return isoDateTime;
  return new Intl.DateTimeFormat('ru-RU', {
    day: '2-digit',
    month: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
  }).format(date);
}

const MONTHS_RU = [
  'январь',
  'февраль',
  'март',
  'апрель',
  'май',
  'июнь',
  'июль',
  'август',
  'сентябрь',
  'октябрь',
  'ноябрь',
  'декабрь',
];

export function formatPeriodRu(periodYm: string | undefined): string {
  if (!periodYm) return 'текущий месяц';
  const parts = periodYm.split('-');
  if (parts.length !== 2) return periodYm;
  const year = parts[0];
  const monthIdx = Number(parts[1]) - 1;
  const monthName = MONTHS_RU[monthIdx];
  return monthName ? `${monthName} ${year}` : periodYm;
}

export function sanitizeHttpUrl(rawUrl: string | null | undefined): string {
  if (!rawUrl) return '';
  try {
    const parsed = new URL(rawUrl.trim());
    if (parsed.protocol === 'http:' || parsed.protocol === 'https:') {
      return parsed.href;
    }
  } catch {
    return '';
  }
  return '';
}

export function sanitizeMoneyInput(raw: string): string {
  const onlyAllowed = raw.replace(/[^0-9.,]/g, '');
  const match = onlyAllowed.match(/^([0-9]*)([.,])(.*)$/);
  if (!match) {
    return onlyAllowed;
  }
  const intPart = match[1] || '0';
  const sep = match[2];
  const fracPart = match[3].replace(/[.,]/g, '').slice(0, 2);
  return `${intPart}${sep}${fracPart}`;
}
