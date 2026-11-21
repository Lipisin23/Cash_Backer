import { useMemo, useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Check, CreditCard, Layers, Landmark, Plus, Search } from 'lucide-react';
import { apiClient } from '../api/client';
import { BankLogo } from '../components/BankLogo';
import { CardCover } from '../components/CardCover';
import { CategoryIcon } from '../components/CategoryIcon';
import { CustomSelect } from '../components/CustomSelect';
import { formatPercent } from '../utils/format';

interface CatalogScreenProps {
  userCardIds: Set<string>;
  onOpenCard: (cardId: string) => void;
  onToggleWallet: (cardId: string, currentlyInWallet: boolean) => void;
}

export function CatalogScreen({
  userCardIds,
  onOpenCard,
  onToggleWallet,
}: CatalogScreenProps) {
  const [search, setSearch] = useState('');
  const [categoryCode, setCategoryCode] = useState('');
  const [bankSlug, setBankSlug] = useState('');

  const { data: categories = [] } = useQuery({
    queryKey: ['categories'],
    queryFn: () => apiClient.getCategories(),
  });

  const { data: allCards = [] } = useQuery({
    queryKey: ['cards'],
    queryFn: () => apiClient.getCards(),
  });

  const { data: filteredCards = [], isLoading } = useQuery({
    queryKey: ['cards', categoryCode, bankSlug, search],
    queryFn: () =>
      apiClient.getCards({
        category_code: categoryCode || undefined,
        bank_slug: bankSlug || undefined,
        search: search || undefined,
      }),
  });

  const banks = useMemo(() => {
    const map = new Map<string, { name: string; accentColor: string }>();
    allCards.forEach((c) =>
      map.set(c.bank.slug, {
        name: c.bank.name,
        accentColor: c.bank.accent_color,
      })
    );
    return Array.from(map.entries()).map(([slug, info]) => ({
      slug,
      name: info.name,
      accentColor: info.accentColor,
    }));
  }, [allCards]);

  return (
    <div className="screen-stack">
      <section className="panel">
        <div className="panel-head">
          <div>
            <h1 className="section-title">
              <CreditCard size={20} /> Каталог карт
            </h1>
            <p className="section-subtitle">
              Актуальные условия, ставки и лимиты популярных банковских карт.
            </p>
          </div>
        </div>

        <div className="catalog-filters">
          <div className="search-box">
            <Search size={16} />
            <input
              type="text"
              placeholder="Поиск по названию карты или банка..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </div>

          <CustomSelect
            className="catalog-filter-select"
            value={categoryCode}
            onChange={setCategoryCode}
            ariaLabel="Фильтр по категории"
            options={[
              {
                value: '',
                label: 'Все категории',
                icon: <Layers size={14} />,
              },
              ...categories.map((cat) => ({
                value: cat.code,
                label: cat.name,
                icon: <CategoryIcon icon={cat.icon} size={14} />,
              })),
            ]}
          />

          <CustomSelect
            className="catalog-filter-select"
            value={bankSlug}
            onChange={setBankSlug}
            ariaLabel="Фильтр по банку"
            align="right"
            options={[
              {
                value: '',
                label: 'Все банки',
                icon: <Landmark size={14} />,
              },
              ...banks.map((b) => ({
                value: b.slug,
                label: b.name,
                bankSlug: b.slug,
                dotColor: b.accentColor,
              })),
            ]}
          />
        </div>

        {isLoading ? (
          <div className="state-box">Загрузка каталога...</div>
        ) : filteredCards.length === 0 ? (
          <div className="state-box">
            По заданным фильтрам карты не найдены.
          </div>
        ) : (
          <div className="catalog-grid">
            {filteredCards.map((card) => {
              const inWallet = userCardIds.has(card.id);
              return (
                <article
                  key={card.id}
                  className="catalog-card"
                  onClick={() => {
                    if (window.matchMedia('(max-width: 600px)').matches) {
                      onOpenCard(card.id);
                    }
                  }}
                >
                  <div>
                    <div className="catalog-cover-row">
                      <CardCover
                        slug={card.slug}
                        bankSlug={card.bank.slug}
                        cardName={card.name}
                        bankName={card.bank.name}
                        size="md"
                      />
                      <div className="catalog-card-top">
                        <div className="bank-pill">
                          <BankLogo
                            bankSlug={card.bank.slug}
                            bankName={card.bank.name}
                            accentColor={card.bank.accent_color}
                            size={18}
                          />
                          {card.bank.name}
                        </div>
                        <span
                          className={`badge ${card.is_cash_rub ? 'badge-rub' : 'badge-points'}`}
                        >
                          {card.reward_label}
                        </span>
                      </div>
                    </div>
                    <h2 className="catalog-card-title">{card.name}</h2>
                    <p className="catalog-highlights">{card.highlights}</p>

                    <div className="catalog-rates">
                      {card.top_categories.map((tc) => (
                        <div key={tc.category_code} className="catalog-rate-row">
                          <span>{tc.category_name}</span>
                          <strong>{formatPercent(tc.rate_percent)}</strong>
                        </div>
                      ))}
                    </div>
                  </div>

                  <div
                    className="catalog-actions"
                    onClick={(e) => e.stopPropagation()}
                  >
                    <button
                      type="button"
                      className="btn btn-outline btn-sm"
                      onClick={() => onOpenCard(card.id)}
                    >
                      Все условия
                    </button>
                    <button
                      type="button"
                      className={`btn btn-sm ${inWallet ? 'btn-secondary' : 'btn-primary'}`}
                      onClick={() => onToggleWallet(card.id, inWallet)}
                    >
                      {inWallet ? (
                        <>
                          <Check size={14} /> В моих картах
                        </>
                      ) : (
                        <>
                          <Plus size={14} /> В мои карты
                        </>
                      )}
                    </button>
                  </div>
                </article>
              );
            })}
          </div>
        )}
      </section>
    </div>
  );
}
