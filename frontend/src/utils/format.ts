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
  if (!isoDate) return 'Бессрочно';
  const parts = isoDate.split('-');
  if (parts.length !== 3) return isoDate;
  return `${parts[2]}.${parts[1]}.${parts[0]}`;
}
