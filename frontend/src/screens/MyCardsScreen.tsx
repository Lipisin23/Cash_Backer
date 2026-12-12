import { useEffect, useLayoutEffect, useRef, useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import {
  Check,
  ChevronDown,
  ReceiptText,
  Trash2,
  Wallet,
  X,
} from 'lucide-react';
import { apiClient } from '../api/client';
import { BankLogo } from '../components/BankLogo';
import { CardCover } from '../components/CardCover';
import { InteractivePiggyBank } from '../components/InteractivePiggyBank';
import { PurchasesModal } from '../components/PurchasesModal';
import type { UserCard } from '../types/api';
import {
  formatPercent,
  formatPeriodRu,
  formatRub,
  sanitizeMoneyInput,
} from '../utils/format';

interface MyCardsScreenProps {
  onOpenCard: (cardId: string) => void;
}

function splitCardRules(uc: UserCard) {
  const selectableRules = uc.card.rules.filter(
    (r) => r.category_code !== 'ALL_PURCHASES' && r.requires_monthly_selection
  );
  const autoRules = uc.card.rules.filter(
    (r) => r.category_code !== 'ALL_PURCHASES' && !r.requires_monthly_selection
  );
  const fallbackRule = uc.card.rules.find(
    (r) => r.category_code === 'ALL_PURCHASES'
  );
  return { selectableRules, autoRules, fallbackRule };
}

export function MyCardsScreen({ onOpenCard }: MyCardsScreenProps) {
  const queryClient = useQueryClient();
  const statLabelRef = useRef<HTMLSpanElement>(null);
  const holderStackRef = useRef<HTMLDivElement>(null);
  const [limitDrafts, setLimitDrafts] = useState<Record<string, string>>({});
  const [focusedCardId, setFocusedCardId] = useState<string | null>(null);
  const [isWalletExpanded, setIsWalletExpanded] = useState<boolean>(false);
  const [purchasesOpen, setPurchasesOpen] = useState<boolean>(false);

  const { data: myCards = [], isLoading } = useQuery({
    queryKey: ['my-cards'],
    queryFn: () => apiClient.getMyCards(),
  });

  const { data: stats } = useQuery({
    queryKey: ['stats'],
    queryFn: () => apiClient.getStats(),
  });

  const focusedCard = myCards.find((uc) => uc.id === focusedCardId) ?? null;

  useLayoutEffect(() => {
    const stack = holderStackRef.current;
    if (!stack) return;

    const updateSlotHeight = () => {
      const cardEl = stack.querySelector<HTMLElement>('.wallet-holder-card');
      const metaEl = stack.querySelector<HTMLElement>('.wallet-holder-meta');
      if (!cardEl) return;
      const cardH = cardEl.offsetHeight;
      const metaH = metaEl ? metaEl.offsetHeight : 36;
      if (cardH > 0) {
        stack.style.setProperty('--slot-open-h', `${cardH + metaH + 14}px`);
      }
    };

    updateSlotHeight();
    if (typeof ResizeObserver === 'undefined') return;
    const ro = new ResizeObserver(updateSlotHeight);
    ro.observe(stack);
    return () => ro.disconnect();
  }, [myCards.length, isWalletExpanded]);

  useEffect(() => {
    if (!focusedCard) return;
    const prevOverflow = document.body.style.overflow;
    document.body.style.overflow = 'hidden';
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape' && !document.querySelector('.modal-backdrop')) {
        setFocusedCardId(null);
      }
    };
    window.addEventListener('keydown', onKeyDown);
    return () => {
      document.body.style.overflow = prevOverflow;
      window.removeEventListener('keydown', onKeyDown);
    };
  }, [focusedCard]);

  const invalidateWallet = () => {
    queryClient.invalidateQueries({ queryKey: ['my-cards'] });
    queryClient.invalidateQueries({ queryKey: ['recommendations'] });
  };

  const removeMutation = useMutation({
    mutationFn: (userCardId: string) => apiClient.removeMyCard(userCardId),
    onSuccess: (updatedCards, removedId) => {
      queryClient.setQueryData(['my-cards'], updatedCards);
      queryClient.invalidateQueries({ queryKey: ['recommendations'] });
      if (focusedCardId === removedId) {
        setFocusedCardId(null);
      }
    },
  });

  const categoriesMutation = useMutation({
    mutationFn: ({
      userCardId,
      codes,
    }: {
      userCardId: string;
      codes: string[];
    }) => apiClient.updateMyCardCategories(userCardId, codes),
    onMutate: async ({ userCardId, codes }) => {
      await queryClient.cancelQueries({ queryKey: ['my-cards'] });
      const previousCards = queryClient.getQueryData<UserCard[]>(['my-cards']);
      queryClient.setQueryData<UserCard[]>(['my-cards'], (old = []) =>
        old.map((uc) =>
          uc.id === userCardId ? { ...uc, selected_category_codes: codes } : uc
        )
      );
      return { previousCards };
    },
    onError: (_err, _vars, ctx) => {
      if (ctx?.previousCards) {
        queryClient.setQueryData(['my-cards'], ctx.previousCards);
      }
    },
    onSuccess: (updatedCards) => {
      queryClient.setQueryData(['my-cards'], updatedCards);
      queryClient.invalidateQueries({ queryKey: ['recommendations'] });
    },
  });

  const limitMutation = useMutation({
    mutationFn: ({
      userCardId,
      usedRub,
    }: {
      userCardId: string;
      usedRub: string;
    }) => apiClient.updateMyCardLimit(userCardId, usedRub),
    onSuccess: (_data, vars) => {
      setLimitDrafts((prev) => {
        const next = { ...prev };
        delete next[vars.userCardId];
        return next;
      });
      invalidateWallet();
    },
  });

  const walletError =
    removeMutation.error ??
    categoriesMutation.error ??
    limitMutation.error;

  const dismissWalletError = () => {
    removeMutation.reset();
    categoriesMutation.reset();
    limitMutation.reset();
  };

  const toggleCategory = (uc: UserCard, categoryCode: string) => {
    const exists = uc.selected_category_codes.includes(categoryCode);
    let next: string[];
    if (exists) {
      next = uc.selected_category_codes.filter((c) => c !== categoryCode);
    } else {
      if (
        uc.card.max_selected_categories > 0 &&
        uc.selected_category_codes.length >= uc.card.max_selected_categories
      ) {
        return;
      }
      next = [...uc.selected_category_codes, categoryCode];
    }
    categoriesMutation.mutate({ userCardId: uc.id, codes: next });
  };

  return (
    <div className="screen-stack">
      {/* Статистика */}
      <section className="panel stat-panel">
        <div className="stat-header">
          <InteractivePiggyBank targetRef={statLabelRef} />
          <div>
            <div className="stat-label">
              <span ref={statLabelRef} className="stat-label-text">
                Начислено за {formatPeriodRu(stats?.period_ym)}
              </span>
            </div>
            <div className="stat-value">
              +{formatRub(stats?.total_cashback_rub ?? '0')}
            </div>
          </div>
        </div>
        <div className="stat-side">
          <div className="stat-sub">
            Учтено покупок: {stats?.purchases_count ?? 0} · на сумму{' '}
            {formatRub(stats?.total_spent_rub ?? '0')}
          </div>
          <button
            type="button"
            className="btn btn-outline btn-sm stat-purchases-btn"
            onClick={() => setPurchasesOpen(true)}
          >
            <ReceiptText size={15} />
            <span>Посмотреть покупки</span>
          </button>
        </div>
      </section>

      {/* Мои карты */}
      <section className="panel">
        <div className="panel-head">
          <div>
            <h1 className="section-title">
              <Wallet size={20} /> Мои карты
            </h1>
            <p className="section-subtitle">
              Выберите повышенные категории на месяц и отслеживайте остаток
              месячного лимита.
            </p>
          </div>
        </div>

        {walletError && (
          <div className="state-box state-error state-dismissible" role="alert">
            <span>
              Ошибка операции с картой: {(walletError as Error).message}
            </span>
            <button
              type="button"
              className="state-close-btn"
              onClick={dismissWalletError}
              aria-label="Скрыть ошибку"
            >
              <X size={15} />
            </button>
          </div>
        )}

        {isLoading && <div className="state-box">Загрузка кошелька...</div>}

        {!isLoading && myCards.length === 0 && (
          <div className="state-box">
            У вас пока нет добавленных карт. Добавьте карты в разделе «Каталог карт».
          </div>
        )}

        {!isLoading && myCards.length > 0 && (
          <>
            <div className="table-wrap">
              <table className="wallet-table">
                <thead>
                  <tr>
                    <th>Карта</th>
                    <th>Категории на месяц</th>
                    <th>
                      Получено за {formatPeriodRu(myCards[0].period_ym)}
                    </th>
                    <th>Действия</th>
                  </tr>
                </thead>
                <tbody>
                  {myCards.map((uc) => {
                    const { selectableRules, autoRules, fallbackRule } =
                      splitCardRules(uc);
                    const serverLimitValue = uc.used_cashback_rub.replace(
                      /\.00$/,
                      ''
                    );
                    const draftValue = limitDrafts[uc.id] ?? serverLimitValue;
                    const normalizedDraft = draftValue
                      .trim()
                      .replace(/\s+/g, '')
                      .replace(',', '.');
                    const isValidDraft = /^\d+(\.\d{1,2})?$/.test(
                      normalizedDraft
                    );
                    const isDirty =
                      limitDrafts[uc.id] !== undefined &&
                      limitDrafts[uc.id] !== serverLimitValue;

                    const hasUnlimited = uc.card.rules.some(
                      (r) => r.monthly_limit_rub === null
                    );
                    const maxMonthlyLimit = uc.card.rules.reduce((max, r) => {
                      if (r.monthly_limit_rub === null) return max;
                      const v = Number(r.monthly_limit_rub);
                      return v > max ? v : max;
                    }, 0);

                    return (
                      <tr key={uc.id}>
                        <td>
                          <div className="wallet-card-cell">
                            <CardCover
                              slug={uc.card.slug}
                              bankSlug={uc.card.bank.slug}
                              cardName={uc.card.name}
                              bankName={uc.card.bank.name}
                              size="xs"
                            />
                            <div>
                              <div className="bank-pill">
                                <BankLogo
                                  bankSlug={uc.card.bank.slug}
                                  bankName={uc.card.bank.name}
                                  accentColor={uc.card.bank.accent_color}
                                  size={18}
                                />
                                {uc.card.bank.name}
                              </div>
                              <div className="wallet-card-name">
                                {uc.card.name}
                              </div>
                              <div className="text-muted wallet-card-meta">
                                {uc.card.reward_label}
                              </div>
                              {fallbackRule && (
                                <div className="text-muted wallet-card-meta">
                                  На всё остальное:{' '}
                                  {formatPercent(fallbackRule.rate_percent)}
                                </div>
                              )}
                            </div>
                          </div>
                        </td>

                        <td>
                          {selectableRules.length > 0 ? (
                            <div>
                              <div className="cat-limit-hint">
                                Выбрано {uc.selected_category_codes.length} из{' '}
                                {uc.card.max_selected_categories}:
                              </div>
                              <div className="chip-group">
                                {selectableRules.map((rule) => {
                                  const active =
                                    uc.selected_category_codes.includes(
                                      rule.category_code
                                    );
                                  const limitReached =
                                    !active &&
                                    uc.card.max_selected_categories > 0 &&
                                    uc.selected_category_codes.length >=
                                      uc.card.max_selected_categories;
                                  return (
                                    <button
                                      key={rule.id}
                                      type="button"
                                      disabled={limitReached}
                                      className={`cat-chip ${active ? 'active' : ''}`}
                                      onClick={() =>
                                        toggleCategory(uc, rule.category_code)
                                      }
                                    >
                                      {active && <Check size={12} />}
                                      {rule.category_name}{' '}
                                      <strong>
                                        {formatPercent(rule.rate_percent)}
                                      </strong>
                                    </button>
                                  );
                                })}
                              </div>
                            </div>
                          ) : (
                            <div className="chip-group">
                              {autoRules.map((rule) => (
                                <span key={rule.id} className="cat-chip static">
                                  {rule.category_name}{' '}
                                  <strong>
                                    {formatPercent(rule.rate_percent)}
                                  </strong>
                                </span>
                              ))}
                              {autoRules.length === 0 && (
                                <span className="text-muted">
                                  Только базовая ставка
                                </span>
                              )}
                            </div>
                          )}
                        </td>

                        <td>
                          <div className="limit-editor">
                            <div className="limit-input-wrap">
                              <input
                                type="text"
                                inputMode="decimal"
                                className="limit-input"
                                value={draftValue}
                                onChange={(e) =>
                                  setLimitDrafts((prev) => ({
                                    ...prev,
                                    [uc.id]: sanitizeMoneyInput(e.target.value),
                                  }))
                                }
                                aria-label={`Использованный кэшбэк для ${uc.card.name}`}
                              />
                              <span>₽</span>
                            </div>
                            {isDirty && (
                              <button
                                type="button"
                                className="btn btn-primary btn-sm"
                                disabled={
                                  !isValidDraft || limitMutation.isPending
                                }
                                onClick={() =>
                                  limitMutation.mutate({
                                    userCardId: uc.id,
                                    usedRub: normalizedDraft,
                                  })
                                }
                              >
                                Сохранить
                              </button>
                            )}
                          </div>
                          {isDirty && !isValidDraft && (
                            <div className="text-danger">
                              Введите число (например, 450 или 450.50)
                            </div>
                          )}
                          <div className="text-muted">
                            Лимит:{' '}
                            {hasUnlimited
                              ? 'без ограничений'
                              : `${formatRub(maxMonthlyLimit)}/мес`}
                          </div>
                        </td>

                        <td>
                          <div className="row-actions">
                            <button
                              type="button"
                              className="btn btn-outline btn-sm"
                              onClick={() => onOpenCard(uc.card_id)}
                            >
                              Условия
                            </button>
                            <button
                              type="button"
                              className="icon-btn icon-btn-danger"
                              onClick={() => removeMutation.mutate(uc.id)}
                              title="Удалить из Моих карт"
                              aria-label={`Удалить ${uc.card.name}`}
                            >
                              <Trash2 size={16} />
                            </button>
                          </div>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>

            {/* Кардхолдер для смартфонов */}
            <div className="wallet-holder-wrap">
              <div
                className={`wallet-holder ${isWalletExpanded ? 'is-expanded' : ''}`}
              >
                <div ref={holderStackRef} className="wallet-holder-stack">
                  {myCards.map((uc, idx) => {
                    const isFront = idx === myCards.length - 1;

                    return (
                      <div
                        key={uc.id}
                        className={`wallet-holder-slot ${isFront ? 'is-front' : ''}`}
                        style={{ zIndex: idx + 1 }}
                      >
                        <button
                          type="button"
                          className="wallet-holder-card"
                          onClick={() => setFocusedCardId(uc.id)}
                          aria-label={`Открыть карту ${uc.card.name} для выбора категорий`}
                        >
                          <CardCover
                            slug={uc.card.slug}
                            bankSlug={uc.card.bank.slug}
                            cardName={uc.card.name}
                            bankName={uc.card.bank.name}
                            size="lg"
                          />
                        </button>
                        <div
                          className="wallet-holder-meta-wrap"
                          aria-hidden={!isWalletExpanded}
                        >
                          <div className="wallet-holder-meta-inner">
                            <div className="wallet-holder-meta">
                              <div className="wallet-holder-card-name">
                                {uc.card.name}
                              </div>
                              <div className="wallet-holder-bank">
                                <BankLogo
                                  bankSlug={uc.card.bank.slug}
                                  bankName={uc.card.bank.name}
                                  accentColor={uc.card.bank.accent_color}
                                  size={16}
                                />
                                <span>{uc.card.bank.name}</span>
                              </div>
                            </div>
                          </div>
                        </div>
                      </div>
                    );
                  })}
                </div>

                <button
                  type="button"
                  className="wallet-holder-toggle"
                  onClick={() => setIsWalletExpanded((v) => !v)}
                  aria-expanded={isWalletExpanded}
                >
                  <span>{isWalletExpanded ? 'Свернуть' : 'Развернуть'}</span>
                  <ChevronDown size={16} className="wallet-holder-chevron" />
                </button>
              </div>
            </div>
          </>
        )}
      </section>

      {focusedCard && (() => {
        const { selectableRules, autoRules, fallbackRule } =
          splitCardRules(focusedCard);
        const selectedCount = focusedCard.selected_category_codes.length;
        const maxCount = focusedCard.card.max_selected_categories;

        return (
          <div
            className="wallet-focus-backdrop"
            onClick={() => setFocusedCardId(null)}
            role="dialog"
            aria-modal="true"
            aria-label={`Настройка карты ${focusedCard.card.name}`}
          >
            <div
              className="wallet-focus-sheet"
              onClick={(e) => e.stopPropagation()}
            >
              <div className="wallet-focus-header">
                <div className="bank-pill">
                  <BankLogo
                    bankSlug={focusedCard.card.bank.slug}
                    bankName={focusedCard.card.bank.name}
                    accentColor={focusedCard.card.bank.accent_color}
                    size={20}
                  />
                  {focusedCard.card.bank.name}
                </div>
                <button
                  type="button"
                  className="icon-btn"
                  onClick={() => setFocusedCardId(null)}
                  aria-label="Закрыть карточку"
                >
                  <X size={18} />
                </button>
              </div>

              <div className="wallet-focus-hero">
                <div className="wallet-focus-cover">
                  <CardCover
                    slug={focusedCard.card.slug}
                    bankSlug={focusedCard.card.bank.slug}
                    cardName={focusedCard.card.name}
                    bankName={focusedCard.card.bank.name}
                    size="lg"
                  />
                </div>
                <h2 className="wallet-focus-title">{focusedCard.card.name}</h2>
                <p className="wallet-focus-sub">
                  {focusedCard.card.reward_label}
                  {fallbackRule
                    ? ` · На всё: ${formatPercent(fallbackRule.rate_percent)}`
                    : ''}
                </p>
              </div>

              <div className="wallet-focus-cats">
                <div className="wallet-focus-cats-head">
                  <span className="wallet-focus-cats-label">
                    Категории на месяц
                  </span>
                  {selectableRules.length > 0 && (
                    <span
                      className={`wallet-focus-counter ${
                        selectedCount > 0 ? 'has-selected' : ''
                      }`}
                    >
                      Выбрано {selectedCount} из {maxCount}
                    </span>
                  )}
                </div>

                {selectableRules.length > 0 ? (
                  <div className="wallet-focus-chips">
                    {selectableRules.map((rule) => {
                      const active =
                        focusedCard.selected_category_codes.includes(
                          rule.category_code
                        );
                      const limitReached =
                        !active && maxCount > 0 && selectedCount >= maxCount;
                      return (
                        <button
                          key={rule.id}
                          type="button"
                          disabled={limitReached}
                          className={`cat-chip wallet-focus-chip ${
                            active ? 'active' : ''
                          }`}
                          onClick={() =>
                            toggleCategory(focusedCard, rule.category_code)
                          }
                        >
                          {active && <Check size={14} />}
                          {rule.category_name}{' '}
                          <strong>{formatPercent(rule.rate_percent)}</strong>
                        </button>
                      );
                    })}
                  </div>
                ) : (
                  <div className="wallet-focus-chips">
                    {autoRules.map((rule) => (
                      <span
                        key={rule.id}
                        className="cat-chip static wallet-focus-chip"
                      >
                        {rule.category_name}{' '}
                        <strong>{formatPercent(rule.rate_percent)}</strong>
                      </span>
                    ))}
                    {autoRules.length === 0 && (
                      <span className="text-muted">
                        Только базовая ставка - категории выбирать не нужно
                      </span>
                    )}
                  </div>
                )}

                {categoriesMutation.isError && (
                  <div className="state-box state-error" role="alert">
                    Не удалось сохранить категории:{' '}
                    {(categoriesMutation.error as Error).message}
                  </div>
                )}
              </div>

              <div className="wallet-focus-footer">
                <button
                  type="button"
                  className="btn btn-outline"
                  onClick={() => onOpenCard(focusedCard.card_id)}
                >
                  Условия
                </button>
                <button
                  type="button"
                  className="icon-btn icon-btn-danger"
                  onClick={() => removeMutation.mutate(focusedCard.id)}
                  title="Удалить из Моих карт"
                  aria-label={`Удалить ${focusedCard.card.name}`}
                >
                  <Trash2 size={17} />
                </button>
                <button
                  type="button"
                  className="btn btn-primary"
                  onClick={() => setFocusedCardId(null)}
                >
                  Готово
                </button>
              </div>
            </div>
          </div>
        );
      })()}
      {purchasesOpen && (
        <PurchasesModal
          stats={stats}
          myCards={myCards}
          onClose={() => setPurchasesOpen(false)}
        />
      )}
    </div>
  );
}
