import { useMemo, useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import {
  AlertTriangle,
  ArrowUpRight,
  CheckCircle2,
  ChevronDown,
  ExternalLink,
  Search,
  Sparkles,
} from 'lucide-react';
import { apiClient } from '../api/client';
import { CategoryIcon } from '../components/CategoryIcon';
import type { RecommendationItem } from '../types/api';
import { formatDateRu, formatRub } from '../utils/format';

interface QuickCalcScreenProps {
  onOpenCard: (cardId: string) => void;
  onGoToMyCards: () => void;
}

const AMOUNT_PRESETS = ['500', '2500', '5000', '10000'];

function formatTopHeading(count: number): string {
  if (count <= 0) {
    return 'Ваши карты для оплаты';
  }
  const mod100 = count % 100;
  const mod10 = count % 10;
  if (mod100 >= 11 && mod100 <= 14) {
    return `Топ-${count} выгодных карт`;
  }
  if (mod10 === 1) {
    return `Топ-${count} выгодная карта`;
  }
  if (mod10 >= 2 && mod10 <= 4) {
    return `Топ-${count} выгодные карты`;
  }
  return `Топ-${count} выгодных карт`;
}

export function QuickCalcScreen({
  onOpenCard,
  onGoToMyCards,
}: QuickCalcScreenProps) {
  const queryClient = useQueryClient();
  const [selectedCategory, setSelectedCategory] = useState<string>('SUPERMARKETS');
  const [categorySearch, setCategorySearch] = useState<string>('');
  const [amountInput, setAmountInput] = useState<string>('2500');
  const [showAllResults, setShowAllResults] = useState<boolean>(false);
  const [paidFeedback, setPaidFeedback] = useState<string | null>(null);

  const { data: categories = [] } = useQuery({
    queryKey: ['categories'],
    queryFn: () => apiClient.getCategories(),
  });

  const normalizedAmount = useMemo(() => {
    const cleaned = amountInput.replace(/\s+/g, '').replace(',', '.');
    if (!cleaned || !/^\d+(\.\d{0,2})?$/.test(cleaned)) {
      return '0.00';
    }
    return cleaned;
  }, [amountInput]);

  const {
    data: recommendation,
    isFetching,
    error,
  } = useQuery({
    queryKey: ['recommendations', selectedCategory, normalizedAmount, 'my_cards'],
    queryFn: () =>
      apiClient.getRecommendations({
        category_code: selectedCategory,
        amount_rub: normalizedAmount,
        scope: 'my_cards',
      }),
    enabled: Number(normalizedAmount) > 0,
  });

  const recordMutation = useMutation({
    mutationFn: (item: RecommendationItem) =>
      apiClient.recordPurchase({
        card_id: item.card_id,
        category_code: selectedCategory,
        amount_rub: normalizedAmount,
        cashback_rub: item.cashback_rub,
      }),
    onSuccess: (_data, item) => {
      queryClient.invalidateQueries({ queryKey: ['my-cards'] });
      queryClient.invalidateQueries({ queryKey: ['recommendations'] });
      queryClient.invalidateQueries({ queryKey: ['stats'] });
      setPaidFeedback(
        `Покупка зафиксирована: ${item.card_name}, +${item.cashback_rub} ₽ учтены в лимите и статистике`
      );
      window.setTimeout(() => setPaidFeedback(null), 4000);
    },
  });

  const filteredCategories = useMemo(() => {
    const q = categorySearch.trim().toLowerCase();
    if (!q) return categories;
    return categories.filter(
      (c) =>
        c.name.toLowerCase().includes(q) || c.code.toLowerCase().includes(q)
    );
  }, [categories, categorySearch]);

  const otherResults = useMemo(() => {
    if (!recommendation) return [];
    return recommendation.all_results.slice(3);
  }, [recommendation]);

  const displayedCount = recommendation
    ? showAllResults
      ? recommendation.all_results.length
      : recommendation.top_3.length
    : 3;

  const renderRecCard = (item: RecommendationItem) => (
    <article
      key={item.card_id}
      className={`rec-card ${item.rank === 1 ? 'rank-1' : ''}`}
    >
      <div className="rec-card-top">
        <span className={`rank-badge rank-${item.rank}`}>
          {item.rank === 1 ? '№ 1 · Лучшая' : `№ ${item.rank}`}
        </span>
        <div className="rec-badges">
          {item.is_limit_capped && (
            <span className="badge badge-warn">
              <AlertTriangle size={12} /> Потолок лимита
            </span>
          )}
          {item.is_fallback_rate && (
            <span className="badge badge-info">Базовая ставка</span>
          )}
        </div>
      </div>

      <div className="rec-card-identity">
        <div className="bank-pill">
          <span
            className="bank-dot"
            style={{ backgroundColor: item.bank_accent }}
          />
          {item.bank_name}
        </div>
        <h3 className="rec-card-name">{item.card_name}</h3>
      </div>

      <div className="rec-payout">
        <div className="payout-amount">+{formatRub(item.cashback_rub)}</div>
        <div className="payout-rate">
          экономия · {item.reward_label}
        </div>
      </div>

      <p className="rec-explanation">{item.explanation}</p>

      <div className="rec-limits-row">
        <span>
          Остаток лимита:{' '}
          <strong>
            {item.remaining_limit_rub === null
              ? 'Без лимита'
              : formatRub(item.remaining_limit_rub)}
          </strong>
        </span>
        <span>до {formatDateRu(item.valid_until)}</span>
      </div>

      <div className="rec-card-actions">
        <button
          type="button"
          className="btn btn-outline btn-sm"
          onClick={() => onOpenCard(item.card_id)}
        >
          Условия карты
        </button>
        {item.is_user_card && (
          <button
            type="button"
            className="btn btn-primary btn-sm"
            disabled={recordMutation.isPending || Number(item.cashback_rub) <= 0}
            onClick={() => recordMutation.mutate(item)}
            title="Зафиксировать покупку и обновить остаток лимита"
          >
            Оплатил этой картой
          </button>
        )}
      </div>
    </article>
  );

  return (
    <div className="screen-stack">
      {/* Экран 1: Быстрый расчёт «у кассы за 3–5 секунд» */}
      <section className="panel calc-panel">
        <div className="panel-head">
          <div>
            <h1 className="section-title">Какую карту достать на кассе?</h1>
            <p className="section-subtitle">
              Выберите категорию и сумму — подскажем, какой из ваших карт
              выгоднее оплатить.
            </p>
          </div>
        </div>

        <div className="calc-grid">
          <div className="calc-block">
            <div className="block-label-row">
              <label className="field-label" htmlFor="category-search">
                1. Категория покупки
              </label>
              <div className="search-inline">
                <Search size={14} />
                <input
                  id="category-search"
                  type="text"
                  placeholder="Поиск категории..."
                  value={categorySearch}
                  onChange={(e) => setCategorySearch(e.target.value)}
                />
              </div>
            </div>

            <div className="category-grid">
              {filteredCategories.map((cat) => {
                const isSelected = cat.code === selectedCategory;
                return (
                  <button
                    key={cat.id}
                    type="button"
                    className={`category-tile ${isSelected ? 'selected' : ''}`}
                    onClick={() => setSelectedCategory(cat.code)}
                  >
                    <span className="cat-icon">
                      <CategoryIcon icon={cat.icon} size={18} />
                    </span>
                    <span className="cat-name">{cat.name}</span>
                  </button>
                );
              })}
              {filteredCategories.length === 0 && (
                <div className="empty-inline">Категория не найдена</div>
              )}
            </div>
          </div>

          <div className="calc-block amount-block">
            <label className="field-label" htmlFor="amount-input">
              2. Сумма чека
            </label>
            <div className="amount-input-wrap">
              <input
                id="amount-input"
                type="text"
                inputMode="decimal"
                className="amount-input"
                value={amountInput}
                onChange={(e) => setAmountInput(e.target.value)}
                placeholder="2500"
              />
              <span className="currency-suffix">₽</span>
            </div>

            <div className="presets-row">
              {AMOUNT_PRESETS.map((preset) => (
                <button
                  key={preset}
                  type="button"
                  className={`preset-btn ${
                    normalizedAmount === preset ||
                    normalizedAmount === `${preset}.00`
                      ? 'active'
                      : ''
                  }`}
                  onClick={() => setAmountInput(preset)}
                >
                  {formatRub(preset)}
                </button>
              ))}
            </div>
          </div>
        </div>
      </section>

      {paidFeedback && (
        <div className="toast-banner">
          <CheckCircle2 size={18} />
          <span>{paidFeedback}</span>
        </div>
      )}

      {/* Экран 2: Результаты расчёта */}
      <section className="results-section">
        <div className="results-header">
          <h2 className="section-title">
            <span key={displayedCount} className="heading-fade">
              {formatTopHeading(displayedCount)}
            </span>
            {isFetching && <span className="updating-pill">Пересчёт...</span>}
          </h2>
          {recommendation && otherResults.length > 0 && (
            <button
              type="button"
              className={`show-all-btn ${showAllResults ? 'expanded' : ''}`}
              onClick={() => setShowAllResults((v) => !v)}
              aria-expanded={showAllResults}
            >
              <span>
                {showAllResults
                  ? 'Свернуть до Топ-3'
                  : `Показать все (${recommendation.all_results.length})`}
              </span>
              <ChevronDown size={16} className="show-all-chevron" />
            </button>
          )}
        </div>

        {Number(normalizedAmount) <= 0 && (
          <div className="state-box">
            Введите сумму покупки больше 0 ₽, чтобы рассчитать кэшбэк.
          </div>
        )}

        {error && (
          <div className="state-box state-error">
            Ошибка расчёта: {(error as Error).message}
          </div>
        )}

        {Number(normalizedAmount) > 0 &&
          recommendation &&
          recommendation.top_3.length === 0 && (
            <div className="state-box">
              У вас пока нет добавленных карт — вы не можете оплатить покупку
              картой, которой нет в кошельке.{' '}
              <button
                type="button"
                className="link-btn"
                onClick={onGoToMyCards}
              >
                Добавить свои карты в разделе «Мои карты»
              </button>
              .
            </div>
          )}

        {Number(normalizedAmount) > 0 &&
          recommendation &&
          recommendation.top_3.length > 0 && (
            <>
              <div className="top3-grid">
                {recommendation.top_3.map(renderRecCard)}
              </div>

              {otherResults.length > 0 && (
                <div
                  className={`extra-cards-collapse ${showAllResults ? 'open' : ''}`}
                  aria-hidden={!showAllResults}
                >
                  <div className="extra-cards-collapse-inner">
                    <div className="top3-grid extra-grid">
                      {otherResults.map(renderRecCard)}
                    </div>
                  </div>
                </div>
              )}
            </>
          )}

        {/* Предложение оформить более выгодную карту из каталога */}
        {Number(normalizedAmount) > 0 &&
          recommendation?.better_catalog_offer && (
            <div className="upsell-banner">
              <div className="upsell-left">
                <div className="upsell-icon">
                  <Sparkles size={18} />
                </div>
                <div className="upsell-body">
                  <div className="upsell-eyebrow">
                    {recommendation.top_3.length > 0
                      ? 'Выгоднее среди всех карт'
                      : 'Лучший вариант для оформления'}
                  </div>
                  <div className="upsell-main">
                    <strong>{recommendation.better_catalog_offer.card_name}</strong>{' '}
                    <span className="upsell-bank">
                      ({recommendation.better_catalog_offer.bank_name})
                    </span>{' '}
                    —{' '}
                    {recommendation.top_3.length > 0 ? (
                      <>
                        сэкономите на{' '}
                        <span className="upsell-highlight">
                          {formatRub(recommendation.better_catalog_offer.delta_rub)}
                        </span>{' '}
                        больше (итого{' '}
                        <strong>
                          +{formatRub(recommendation.better_catalog_offer.cashback_rub)}
                        </strong>
                        )
                      </>
                    ) : (
                      <>
                        сэкономите{' '}
                        <span className="upsell-highlight">
                          +{formatRub(recommendation.better_catalog_offer.cashback_rub)}
                        </span>{' '}
                        на этом чеке
                      </>
                    )}
                  </div>
                </div>
              </div>
              <div className="upsell-actions">
                <button
                  type="button"
                  className="btn btn-ghost-light btn-sm"
                  onClick={() =>
                    onOpenCard(recommendation.better_catalog_offer!.card_id)
                  }
                >
                  Условия <ArrowUpRight size={14} />
                </button>
                <a
                  className="btn btn-emerald btn-sm"
                  href={recommendation.better_catalog_offer.apply_url}
                  target="_blank"
                  rel="noopener noreferrer"
                >
                  Оформить карту <ExternalLink size={14} />
                </a>
              </div>
            </div>
          )}
      </section>
    </div>
  );
}
