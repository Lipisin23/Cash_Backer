import { useMemo, useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import {
  Calculator,
  CreditCard,
  LogIn,
  LogOut,
  Trash2,
  User,
  Wallet,
  X,
} from 'lucide-react';
import { apiClient } from './api/client';
import { AuthModal } from './components/AuthModal';
import { CardDetailModal } from './components/CardDetailModal';
import { CatalogScreen } from './screens/CatalogScreen';
import { LandingScreen } from './screens/LandingScreen';
import { MyCardsScreen } from './screens/MyCardsScreen';
import { QuickCalcScreen } from './screens/QuickCalcScreen';

type ActiveTab = 'calc' | 'my-cards' | 'catalog';

export function App() {
  const queryClient = useQueryClient();
  const [activeTab, setActiveTab] = useState<ActiveTab>('calc');
  const [selectedCardId, setSelectedCardId] = useState<string | null>(null);
  const [authModalMode, setAuthModalMode] = useState<'login' | 'register' | null>(null);
  const [showDeleteAccountModal, setShowDeleteAccountModal] = useState(false);

  const { data: account = null, isLoading: isAuthLoading } = useQuery({
    queryKey: ['auth-me'],
    queryFn: () => apiClient.getMe(),
  });

  const { data: myCards = [] } = useQuery({
    queryKey: ['my-cards'],
    queryFn: () => apiClient.getMyCards(),
    enabled: Boolean(account),
  });

  const logoutMutation = useMutation({
    mutationFn: () => apiClient.logout(),
    onSuccess: () => {
      queryClient.setQueryData(['auth-me'], null);
      queryClient.invalidateQueries({ queryKey: ['my-cards'] });
      queryClient.invalidateQueries({ queryKey: ['recommendations'] });
      queryClient.invalidateQueries({ queryKey: ['stats'] });
    },
  });

  const deleteAccountMutation = useMutation({
    mutationFn: () => apiClient.deleteAccount(),
    onSuccess: () => {
      setShowDeleteAccountModal(false);
      queryClient.setQueryData(['auth-me'], null);
      queryClient.invalidateQueries({ queryKey: ['my-cards'] });
      queryClient.invalidateQueries({ queryKey: ['recommendations'] });
      queryClient.invalidateQueries({ queryKey: ['stats'] });
    },
  });

  const userCardIds = useMemo(
    () => new Set(myCards.map((uc) => uc.card_id)),
    [myCards]
  );

  const toggleWalletMutation = useMutation({
    mutationFn: async ({
      cardId,
      currentlyInWallet,
    }: {
      cardId: string;
      currentlyInWallet: boolean;
    }) => {
      if (currentlyInWallet) {
        return apiClient.removeMyCard(cardId);
      }
      return apiClient.addMyCard(cardId);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['my-cards'] });
      queryClient.invalidateQueries({ queryKey: ['recommendations'] });
    },
  });

  if (isAuthLoading) {
    return (
      <div className="landing-loading">
        <div className="landing-loading-inner">
          <div className="brand-logo">₽</div>
          <span className="text-muted">Загрузка...</span>
        </div>
      </div>
    );
  }

  return (
    <>
      {!account ? (
        <LandingScreen
          onLogin={() => setAuthModalMode('login')}
          onRegister={() => setAuthModalMode('register')}
        />
      ) : (
        <div className="app-shell">
          <header className="topbar">
            <div className="topbar-inner">
              <div className="brand">
                <div className="brand-logo">₽</div>
                <div>
                  <div className="brand-name">Советник</div>
                  <div className="brand-sub">Какую карту выбрать для покупки</div>
                </div>
              </div>

          <nav className="nav-tabs" aria-label="Основные разделы">
            <button
              type="button"
              className={`nav-tab ${activeTab === 'calc' ? 'active' : ''}`}
              onClick={() => setActiveTab('calc')}
            >
              <Calculator size={16} /> Быстрый расчёт
            </button>
            <button
              type="button"
              className={`nav-tab ${activeTab === 'my-cards' ? 'active' : ''}`}
              onClick={() => setActiveTab('my-cards')}
            >
              <Wallet size={16} /> Мои карты ({myCards.length})
            </button>
            <button
              type="button"
              className={`nav-tab ${activeTab === 'catalog' ? 'active' : ''}`}
              onClick={() => setActiveTab('catalog')}
            >
              <CreditCard size={16} /> Каталог карт
            </button>
          </nav>

          <div className="account-bar">
            {account ? (
              <>
                <span className="account-pill" title={account.email}>
                  <User size={14} />
                  <span className="account-email">{account.email}</span>
                </span>
                <button
                  type="button"
                  className="btn btn-outline btn-sm"
                  disabled={logoutMutation.isPending}
                  onClick={() => logoutMutation.mutate()}
                  title="Выйти из аккаунта"
                >
                  <LogOut size={14} /> Выйти
                </button>
                <button
                  type="button"
                  className="icon-btn icon-btn-danger"
                  onClick={() => {
                    deleteAccountMutation.reset();
                    setShowDeleteAccountModal(true);
                  }}
                  title="Удалить аккаунт"
                  aria-label="Удалить аккаунт"
                >
                  <Trash2 size={15} />
                </button>
              </>
            ) : (
              <button
                type="button"
                className="btn btn-outline btn-sm"
                onClick={() => setAuthModalMode('login')}
              >
                <LogIn size={14} /> Войти
              </button>
            )}
          </div>
        </div>
      </header>

      <main className="main-container">
        <div key={activeTab} className="screen-enter">
          {activeTab === 'calc' && (
            <QuickCalcScreen
              onOpenCard={setSelectedCardId}
              onGoToMyCards={() => setActiveTab('my-cards')}
            />
          )}

          {activeTab === 'my-cards' && (
            <MyCardsScreen onOpenCard={setSelectedCardId} />
          )}

          {activeTab === 'catalog' && (
            <CatalogScreen
              userCardIds={userCardIds}
              onOpenCard={setSelectedCardId}
              onToggleWallet={(cardId, currentlyInWallet) =>
                toggleWalletMutation.mutate({ cardId, currentlyInWallet })
              }
            />
          )}
        </div>
      </main>

      {selectedCardId && (
        <CardDetailModal
          cardId={selectedCardId}
          isUserCard={userCardIds.has(selectedCardId)}
          onClose={() => setSelectedCardId(null)}
          onToggleWallet={(cardId, currentlyInWallet) =>
            toggleWalletMutation.mutate({ cardId, currentlyInWallet })
          }
        />
      )}

      {showDeleteAccountModal && account && (
        <div
          className="modal-backdrop"
          onClick={() => {
            if (!deleteAccountMutation.isPending) {
              setShowDeleteAccountModal(false);
            }
          }}
          role="dialog"
          aria-modal="true"
        >
          <div
            className="modal-panel auth-modal-panel"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="modal-header">
              <div>
                <h2 className="modal-title">Удалить аккаунт?</h2>
                <p className="section-subtitle">{account.email}</p>
              </div>
              <button
                type="button"
                className="icon-btn"
                disabled={deleteAccountMutation.isPending}
                onClick={() => setShowDeleteAccountModal(false)}
                aria-label="Закрыть"
              >
                <X size={20} />
              </button>
            </div>

            <div className="modal-body">
              <p className="delete-account-warning">
                Аккаунт, все добавленные карты, выбранные категории, лимиты и
                история покупок будут удалены безвозвратно.
              </p>

              {deleteAccountMutation.isError && (
                <div className="state-box state-error">
                  Не удалось удалить аккаунт:{' '}
                  {(deleteAccountMutation.error as Error).message}
                </div>
              )}

              <div className="modal-actions">
                <button
                  type="button"
                  className="btn btn-outline"
                  disabled={deleteAccountMutation.isPending}
                  onClick={() => setShowDeleteAccountModal(false)}
                >
                  Отмена
                </button>
                <button
                  type="button"
                  className="btn btn-danger"
                  disabled={deleteAccountMutation.isPending}
                  onClick={() => deleteAccountMutation.mutate()}
                >
                  <Trash2 size={15} />{' '}
                  {deleteAccountMutation.isPending
                    ? 'Удаляем...'
                    : 'Да, удалить аккаунт'}
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
        </div>
      )}

      {authModalMode !== null && (
        <AuthModal
          initialMode={authModalMode}
          onClose={() => setAuthModalMode(null)}
          onSuccess={(acc) => {
            setAuthModalMode(null);
            queryClient.setQueryData(['auth-me'], acc);
            queryClient.invalidateQueries({ queryKey: ['my-cards'] });
            queryClient.invalidateQueries({ queryKey: ['recommendations'] });
            queryClient.invalidateQueries({ queryKey: ['stats'] });
          }}
        />
      )}
    </>
  );
}

export default App;
