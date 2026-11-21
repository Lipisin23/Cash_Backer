import { useRef, useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import {
  Check,
  Plus,
  Trash2,
  Wallet,
  X,
} from 'lucide-react';
import { apiClient } from '../api/client';
import { BankLogo } from '../components/BankLogo';
import { CardCover } from '../components/CardCover';
import { CustomSelect } from '../components/CustomSelect';
import { InteractivePiggyBank } from '../components/InteractivePiggyBank';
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

export function MyCardsScreen({ onOpenCard }: MyCardsScreenProps) {
  const queryClient = useQueryClient();
  const statLabelRef = useRef<HTMLSpanElement>(null);
  const [selectedToAdd, setSelectedToAdd] = useState<string>('');
  const [limitDrafts, setLimitDrafts] = useState<Record<string, string>>({});

  const { data: myCards = [], isLoading } = useQuery({
    queryKey: ['my-cards'],
    queryFn: () => apiClient.getMyCards(),
  });

  const { data: allCards = [] } = useQuery({
    queryKey: ['cards'],
    queryFn: () => apiClient.getCards(),
  });

  const { data: stats } = useQuery({
    queryKey: ['stats'],
    queryFn: () => apiClient.getStats(),
  });

  const invalidateWallet = () => {
    queryClient.invalidateQueries({ queryKey: ['my-cards'] });
    queryClient.invalidateQueries({ queryKey: ['recommendations'] });
  };

  const addMutation = useMutation({
    mutationFn: (cardId: string) => apiClient.addMyCard(cardId),
    onSuccess: () => {
      setSelectedToAdd('');
      invalidateWallet();
    },
  });

  const removeMutation = useMutation({
    mutationFn: (userCardId: string) => apiClient.removeMyCard(userCardId),
    onSuccess: invalidateWallet,
  });

  const categoriesMutation = useMutation({
    mutationFn: ({
      userCardId,
      codes,
    }: {
      userCardId: string;
      codes: string[];
    }) => apiClient.updateMyCardCategories(userCardId, codes),
    onSuccess: invalidateWallet,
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

  const myCardIds = new Set(myCards.map((uc) => uc.card_id));
  const availableToAdd = allCards.filter((c) => !myCardIds.has(c.id));

  const walletError =
    addMutation.error ??
    removeMutation.error ??
    categoriesMutation.error ??
    limitMutation.error;

  const dismissWalletError = () => {
    addMutation.reset();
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
        <div className="stat-sub">
          Учтено покупок: {stats?.purchases_count ?? 0} · на сумму{' '}
          {formatRub(stats?.total_spent_rub ?? '0')}
        </div>
      </section>

      {/* Добавление карты в Мои карты */}
      <section className="panel">
        <div className="panel-head">
          <div>
            <h1 className="section-title">
              <Wallet size={20} /> Мои карты ({myCards.length})
            </h1>
            <p className="section-subtitle">
              Выберите повышенные категории на месяц и отслеживайте остаток
              месячного лимита.
            </p>
          </div>

          {availableToAdd.length > 0 && (
            <div className="add-card-bar">
              <CustomSelect
                className="add-card-select"
                value={selectedToAdd}
                onChange={setSelectedToAdd}
                placeholder="Выберите карту из каталога..."
                ariaLabel="Выберите карту для добавления"
                align="right"
                options={availableToAdd.map((c) => ({
                  value: c.id,
                  label: c.name,
                  subtitle: c.bank.name,
                  bankSlug: c.bank.slug,
                  dotColor: c.bank.accent_color,
                  cardCover: {
                    slug: c.slug,
                    bankSlug: c.bank.slug,
                    cardName: c.name,
                    bankName: c.bank.name,
                  },
                }))}
              />
              <button
                type="button"
                className="btn btn-primary"
                disabled={!selectedToAdd || addMutation.isPending}
                onClick={() => selectedToAdd && addMutation.mutate(selectedToAdd)}
              >
                <Plus size={16} /> Добавить
              </button>
            </div>
          )}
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
            У вас пока нет добавленных карт. Выберите карту из выпадающего
            списка выше.
          </div>
        )}

        {!isLoading && myCards.length > 0 && (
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
                  const selectableRules = uc.card.rules.filter(
                    (r) =>
                      r.category_code !== 'ALL_PURCHASES' &&
                      r.requires_monthly_selection
                  );
                  const autoRules = uc.card.rules.filter(
                    (r) =>
                      r.category_code !== 'ALL_PURCHASES' &&
                      !r.requires_monthly_selection
                  );
                  const fallbackRule = uc.card.rules.find(
                    (r) => r.category_code === 'ALL_PURCHASES'
                  );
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
                            <div className="wallet-card-name">{uc.card.name}</div>
                            <div className="text-muted">{uc.card.reward_label}</div>
                            {fallbackRule && (
                              <div className="text-muted">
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
                                return (
                                  <button
                                    key={rule.id}
                                    type="button"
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
                                <strong>{formatPercent(rule.rate_percent)}</strong>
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
                              disabled={!isValidDraft || limitMutation.isPending}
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
        )}
      </section>
    </div>
  );
}
