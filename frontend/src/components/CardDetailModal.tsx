import { useCallback, useEffect, useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import {
  Check,
  Coins,
  ExternalLink,
  Plus,
  Trash2,
  X,
} from 'lucide-react';
import { apiClient } from '../api/client';
import { BankLogo } from './BankLogo';
import { CardCover } from './CardCover';
import { formatDateRu, formatPercent, formatRub, sanitizeHttpUrl } from '../utils/format';

interface CardDetailModalProps {
  cardId: string;
  isUserCard: boolean;
  onClose: () => void;
  onToggleWallet: (cardId: string, currentlyInWallet: boolean) => void;
}

export function CardDetailModal({
  cardId,
  isUserCard,
  onClose,
  onToggleWallet,
}: CardDetailModalProps) {
  const [isClosing, setIsClosing] = useState(false);

  const handleClose = useCallback(() => {
    if (isClosing) return;
    setIsClosing(true);
    window.setTimeout(onClose, 180);
  }, [isClosing, onClose]);

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') handleClose();
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [handleClose]);

  const { data: card, isLoading, error } = useQuery({
    queryKey: ['card', cardId],
    queryFn: () => apiClient.getCardDetail(cardId),
  });

  return (
    <div
      className={`modal-backdrop ${isClosing ? 'closing' : ''}`}
      onClick={handleClose}
      role="dialog"
      aria-modal="true"
    >
      <div
        className={`modal-panel ${isClosing ? 'closing' : ''}`}
        onClick={(e) => e.stopPropagation()}
      >
        <div className="modal-header">
          <div className="modal-header-main">
            {card ? (
              <>
                <CardCover
                  slug={card.slug}
                  bankSlug={card.bank.slug}
                  cardName={card.name}
                  bankName={card.bank.name}
                  size="lg"
                />
                <div>
                  <div className="bank-pill">
                    <BankLogo
                      bankSlug={card.bank.slug}
                      bankName={card.bank.name}
                      accentColor={card.bank.accent_color}
                      size={18}
                    />
                    {card.bank.name}
                  </div>
                  <h2 className="modal-title">{card.name}</h2>
                </div>
              </>
            ) : (
              <h2 className="modal-title">Условия карты</h2>
            )}
          </div>
          <button
            type="button"
            className="icon-btn"
            onClick={handleClose}
            aria-label="Закрыть"
          >
            <X size={20} />
          </button>
        </div>

        {isLoading && <div className="state-box">Загрузка условий карты...</div>}
        {error && (
          <div className="state-box state-error">
            Не удалось загрузить карточку: {(error as Error).message}
          </div>
        )}

        {card && (
          <div className="modal-body">
            <div className="detail-meta-row">
              <div className="detail-meta-chip">
                <Coins size={15} />
                Начисление: {card.is_cash_rub ? 'рублями' : card.reward_label}
              </div>
              {card.requires_category_selection && (
                <div className="detail-meta-chip">
                  Выбор категорий: до {card.max_selected_categories} в месяц
                </div>
              )}
            </div>

            {card.caveats.length > 0 && (
              <div className="caveats-box">
                <strong>Важные условия и лимиты:</strong>
                <ul>
                  {card.caveats.map((c, idx) => (
                    <li key={idx}>{c}</li>
                  ))}
                </ul>
              </div>
            )}

            <div className="table-wrap">
              <table className="rules-table">
                <thead>
                  <tr>
                    <th>Категория</th>
                    <th>Ставка</th>
                    <th>Мин. покупка</th>
                    <th>Лимит в месяц</th>
                    <th>Срок действия</th>
                  </tr>
                </thead>
                <tbody>
                  {card.rules.map((rule) => (
                    <tr key={rule.id}>
                      <td>
                        <div className="rule-cat-name">{rule.category_name}</div>
                        <div className="rule-cat-sub">
                          {rule.category_code === 'ALL_PURCHASES'
                            ? 'На все остальные покупки'
                            : rule.requires_monthly_selection
                              ? 'Выбирается в «Моих картах»'
                              : 'Действует автоматически'}
                        </div>
                      </td>
                      <td>
                        <span className="rate-badge">
                          {formatPercent(rule.rate_percent)}
                        </span>
                      </td>
                      <td>{formatRub(rule.min_purchase_rub)}</td>
                      <td>
                        {rule.monthly_limit_rub === null
                          ? 'Без лимита'
                          : formatRub(rule.monthly_limit_rub)}
                      </td>
                      <td className="text-muted">
                        {rule.valid_to
                          ? `${formatDateRu(rule.valid_from)} — ${formatDateRu(rule.valid_to)}`
                          : `с ${formatDateRu(rule.valid_from)}, бессрочно`}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <div className="modal-actions">
              <button
                type="button"
                className={isUserCard ? 'btn btn-secondary' : 'btn btn-primary'}
                onClick={() => onToggleWallet(card.id, isUserCard)}
              >
                {isUserCard ? (
                  <>
                    <Trash2 size={16} /> Убрать из «Моих карт»
                  </>
                ) : (
                  <>
                    <Plus size={16} /> Добавить в «Мои карты»
                  </>
                )}
              </button>

              {sanitizeHttpUrl(card.apply_url) && (
                <a
                  className="btn btn-outline"
                  href={sanitizeHttpUrl(card.apply_url)}
                  target="_blank"
                  rel="noopener noreferrer"
                >
                  Перейти к оформлению <ExternalLink size={15} />
                </a>
              )}

              {isUserCard && (
                <span className="in-wallet-tag">
                  <Check size={14} /> В ваших картах
                </span>
              )}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
