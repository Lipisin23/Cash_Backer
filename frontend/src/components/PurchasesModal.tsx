import { useCallback, useEffect, useMemo, useState } from 'react';
import { ReceiptText, ShoppingBag, X } from 'lucide-react';
import { BankLogo } from './BankLogo';
import { CardCover } from './CardCover';
import type { MonthlyStatsResponse, UserCard } from '../types/api';
import {
  formatDateTimeRu,
  formatPeriodRu,
  formatRub,
  formatShortDateTimeRu,
} from '../utils/format';

interface PurchasesModalProps {
  stats: MonthlyStatsResponse | undefined;
  myCards: UserCard[];
  onClose: () => void;
}

export function PurchasesModal({
  stats,
  myCards,
  onClose,
}: PurchasesModalProps) {
  const [isClosing, setIsClosing] = useState(false);
  const [selectedCategory, setSelectedCategory] = useState<string>('ALL');

  const handleClose = useCallback(() => {
    if (isClosing) return;
    setIsClosing(true);
    window.setTimeout(onClose, 180);
  }, [isClosing, onClose]);

  useEffect(() => {
    const prevOverflow = document.body.style.overflow;
    document.body.style.overflow = 'hidden';
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') handleClose();
    };
    window.addEventListener('keydown', onKeyDown);
    return () => {
      document.body.style.overflow = prevOverflow;
      window.removeEventListener('keydown', onKeyDown);
    };
  }, [handleClose]);

  const cardById = useMemo(() => {
    const map = new Map<string, UserCard['card']>();
    for (const uc of myCards) {
      map.set(uc.card_id, uc.card);
    }
    return map;
  }, [myCards]);

  const purchases = stats?.recent_purchases ?? [];

  const categorySummary = useMemo(() => {
    const map = new Map<
      string,
      { code: string; name: string; count: number; spent: number; cashback: number }
    >();
    for (const item of purchases) {
      const existing = map.get(item.category_code);
      const amount = Number(item.amount_rub) || 0;
      const cashback = Number(item.cashback_rub) || 0;
      if (existing) {
        existing.count += 1;
        existing.spent += amount;
        existing.cashback += cashback;
      } else {
        map.set(item.category_code, {
          code: item.category_code,
          name: item.category_name,
          count: 1,
          spent: amount,
          cashback,
        });
      }
    }
    return Array.from(map.values()).sort((a, b) => b.cashback - a.cashback);
  }, [purchases]);

  const filteredPurchases = useMemo(() => {
    if (selectedCategory === 'ALL') return purchases;
    return purchases.filter((p) => p.category_code === selectedCategory);
  }, [purchases, selectedCategory]);

  const totalSpentNum = Number(stats?.total_spent_rub ?? 0);
  const totalCashbackNum = Number(stats?.total_cashback_rub ?? 0);
  const avgPercentLabel =
    totalSpentNum > 0
      ? `${((totalCashbackNum / totalSpentNum) * 100).toFixed(1).replace(/\.0$/, '')}%`
      : '0%';

  return (
    <div
      className={`modal-backdrop ${isClosing ? 'closing' : ''}`}
      onClick={handleClose}
      role="dialog"
      aria-modal="true"
      aria-label={`Покупки за ${formatPeriodRu(stats?.period_ym)}`}
    >
      <div
        className={`modal-panel purchases-modal-panel ${isClosing ? 'closing' : ''}`}
        onClick={(e) => e.stopPropagation()}
      >
        <div className="modal-header purchases-modal-header">
          <div className="purchases-modal-title-wrap">
            <div className="purchases-modal-badge">
              <ReceiptText size={20} />
            </div>
            <div>
              <h2 className="modal-title">
                Покупки за {formatPeriodRu(stats?.period_ym)}
              </h2>
              <p className="purchases-mobile-summary">
                Покупок: {stats?.purchases_count ?? 0} ·{' '}
                {formatRub(stats?.total_spent_rub ?? '0')} · кэшбэк{' '}
                <strong>+{formatRub(stats?.total_cashback_rub ?? '0')}</strong>
              </p>
            </div>
          </div>
          <button
            type="button"
            className="icon-btn"
            onClick={handleClose}
            aria-label="Закрыть окно покупок"
          >
            <X size={20} />
          </button>
        </div>

        {/* Расширенная аналитика для компьютера */}
        <div className="purchases-desktop-view">
          <div className="purchases-kpi-grid">
            <div className="purchases-kpi-card">
              <span className="purchases-kpi-label">Всего покупок</span>
              <strong className="purchases-kpi-value">
                {stats?.purchases_count ?? 0}
              </strong>
            </div>
            <div className="purchases-kpi-card">
              <span className="purchases-kpi-label">Общие траты</span>
              <strong className="purchases-kpi-value">
                {formatRub(stats?.total_spent_rub ?? '0')}
              </strong>
            </div>
            <div className="purchases-kpi-card is-accent">
              <span className="purchases-kpi-label">Начислено кэшбэка</span>
              <strong className="purchases-kpi-value">
                +{formatRub(stats?.total_cashback_rub ?? '0')}
              </strong>
            </div>
            <div className="purchases-kpi-card">
              <span className="purchases-kpi-label">Средняя ставка</span>
              <strong className="purchases-kpi-value">{avgPercentLabel}</strong>
            </div>
          </div>

          {categorySummary.length > 1 && (
            <div className="purchases-cat-filters">
              <button
                type="button"
                className={`cat-chip ${selectedCategory === 'ALL' ? 'active' : ''}`}
                onClick={() => setSelectedCategory('ALL')}
              >
                Все категории ({purchases.length})
              </button>
              {categorySummary.map((cat) => (
                <button
                  key={cat.code}
                  type="button"
                  className={`cat-chip ${selectedCategory === cat.code ? 'active' : ''}`}
                  onClick={() => setSelectedCategory(cat.code)}
                >
                  {cat.name} ({cat.count}) · +{formatRub(cat.cashback)}
                </button>
              ))}
            </div>
          )}

          {filteredPurchases.length === 0 ? (
            <div className="state-box purchases-empty">
              <ShoppingBag size={22} />
              <span>
                За этот период пока нет зафиксированных покупок. Нажмите «Я
                оплатил этой картой» в калькуляторе, чтобы добавить первую.
              </span>
            </div>
          ) : (
            <div className="purchases-table-scroll">
              <table className="rules-table purchases-table">
                <thead>
                  <tr>
                    <th>Дата и время</th>
                    <th>Категория</th>
                    <th>Карта и банк</th>
                    <th>Сумма</th>
                    <th>Кэшбэк</th>
                    <th>Ставка</th>
                  </tr>
                </thead>
                <tbody>
                  {filteredPurchases.map((item) => {
                    const cardMeta = cardById.get(item.card_id);
                    const amountNum = Number(item.amount_rub);
                    const cashbackNum = Number(item.cashback_rub);
                    const rateLabel =
                      amountNum > 0
                        ? `${((cashbackNum / amountNum) * 100)
                            .toFixed(1)
                            .replace(/\.0$/, '')}%`
                        : '0%';

                    return (
                      <tr key={item.id}>
                        <td className="purchases-date-cell">
                          {formatDateTimeRu(item.created_at)}
                        </td>
                        <td>
                          <span className="purchases-cat-pill">
                            {item.category_name}
                          </span>
                        </td>
                        <td>
                          <div className="purchases-card-cell">
                            <CardCover
                              slug={cardMeta?.slug}
                              bankSlug={cardMeta?.bank.slug}
                              cardName={item.card_name}
                              bankName={item.bank_name}
                              size="xs"
                            />
                            <div>
                              <div className="purchases-card-name">
                                {item.card_name}
                              </div>
                              <div className="purchases-bank-sub">
                                {cardMeta && (
                                  <BankLogo
                                    bankSlug={cardMeta.bank.slug}
                                    bankName={cardMeta.bank.name}
                                    accentColor={cardMeta.bank.accent_color}
                                    size={14}
                                  />
                                )}
                                <span>{item.bank_name}</span>
                              </div>
                            </div>
                          </div>
                        </td>
                        <td className="purchases-amount-cell">
                          {formatRub(item.amount_rub)}
                        </td>
                        <td className="purchases-cashback-cell">
                          +{formatRub(item.cashback_rub)}
                        </td>
                        <td>
                          <span className="rate-pill">{rateLabel}</span>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}
        </div>

        {/* Облегчённый список для телефона */}
        <div className="purchases-mobile-view">
          {purchases.length === 0 ? (
            <div className="state-box purchases-empty">
              <ShoppingBag size={20} />
              <span>Пока нет покупок за этот месяц.</span>
            </div>
          ) : (
            <div className="purchases-mobile-list">
              {purchases.map((item) => (
                <div key={item.id} className="purchase-mobile-row">
                  <div className="purchase-mobile-main">
                    <div className="purchase-mobile-cat">
                      {item.category_name}
                    </div>
                    <div className="purchase-mobile-meta">
                      {item.bank_name} · {item.card_name} ·{' '}
                      {formatShortDateTimeRu(item.created_at)}
                    </div>
                  </div>
                  <div className="purchase-mobile-sums">
                    <div className="purchase-mobile-cashback">
                      +{formatRub(item.cashback_rub)}
                    </div>
                    <div className="purchase-mobile-amount">
                      {formatRub(item.amount_rub)}
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        {stats && stats.purchases_count > purchases.length && (
          <div className="purchases-footer-note">
            Показаны последние {purchases.length} из {stats.purchases_count}{' '}
            покупок за месяц
          </div>
        )}
      </div>
    </div>
  );
}
