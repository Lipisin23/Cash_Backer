import { useEffect, useMemo, useRef, useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import {
  Calculator,
  ChevronDown,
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
  const [viewMode, setViewMode] = useState<'auto' | 'landing' | 'app'>('auto');
  const [selectedCardId, setSelectedCardId] = useState<string | null>(null);
  const [authModalMode, setAuthModalMode] = useState<'login' | 'register' | null>(null);
  const [showDeleteAccountModal, setShowDeleteAccountModal] = useState(false);
  const [deletePassword, setDeletePassword] = useState('');
  const [accountMenuOpen, setAccountMenuOpen] = useState(false);
  const accountMenuRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!accountMenuOpen) return;
    const handlePointerDown = (event: MouseEvent) => {
      if (accountMenuRef.current && !accountMenuRef.current.contains(event.target as Node)) {
        setAccountMenuOpen(false);
      }
    };
    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape') {
        setAccountMenuOpen(false);
      }
    };
    document.addEventListener('mousedown', handlePointerDown);
    document.addEventListener('keydown', handleKeyDown);
    return () => {
      document.removeEventListener('mousedown', handlePointerDown);
      document.removeEventListener('keydown', handleKeyDown);
    };
  }, [accountMenuOpen]);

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
      setViewMode('auto');
      setActiveTab('calc');
      queryClient.setQueryData(['auth-me'], null);
      queryClient.invalidateQueries({ queryKey: ['my-cards'] });
      queryClient.invalidateQueries({ queryKey: ['recommendations'] });
      queryClient.invalidateQueries({ queryKey: ['stats'] });
    },
  });

  const deleteAccountMutation = useMutation({
    mutationFn: (password: string) => apiClient.deleteAccount(password),
    onSuccess: () => {
      setDeletePassword('');
      setShowDeleteAccountModal(false);
      setViewMode('auto');
      setActiveTab('calc');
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

  const handleToggleWallet = (cardId: string, currentlyInWallet: boolean) => {
    if (!account) {
      setAuthModalMode('login');
      return;
    }
    toggleWalletMutation.mutate({ cardId, currentlyInWallet });
  };

  if (isAuthLoading) {
    return (
      <div className="landing-loading">
        <div className="landing-loading-inner">
          <div className="brand-logo">
            <img src="/logo.svg" alt="Кэшбекер" />
          </div>
          <span className="text-muted">Загрузка...</span>
        </div>
      </div>
    );
  }

  const showLanding = viewMode === 'landing' || (viewMode === 'auto' && !account);

  return (
    <>
      {showLanding ? (
        <LandingScreen
          accountEmail={account?.email ?? null}
          onLogin={() => setAuthModalMode('login')}
          onRegister={() => setAuthModalMode('register')}
          onOpenApp={() => {
            setViewMode('app');
            setActiveTab('calc');
          }}
          onOpenMyCards={() => {
            setViewMode('app');
            setActiveTab('my-cards');
          }}
          onLogout={() => logoutMutation.mutate()}
        />
      ) : (
        <div className="app-shell">
          <header className="topbar">
            <div className="topbar-inner">
              <button
                type="button"
                className="brand brand-btn"
                onClick={() => setViewMode('landing')}
                title="Перейти на главную"
                aria-label="Перейти на главную страницу Кэшбекер"
              >
                <div className="brand-logo">
                  <img src="/logo.svg" alt="Кэшбекер" />
                </div>
                <div>
                  <div className="brand-name">Кэшбекер</div>
                  <div className="brand-sub">Какую карту выбрать для покупки</div>
                </div>
              </button>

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
              onClick={() => {
                if (!account) {
                  setAuthModalMode('login');
                  return;
                }
                setActiveTab('my-cards');
              }}
            >
              <Wallet size={16} /> Мои карты{account ? ` (${myCards.length})` : ''}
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
              <div
                ref={accountMenuRef}
                className={`account-menu ${accountMenuOpen ? 'is-open' : ''}`}
              >
                <button
                  type="button"
                  className="account-menu-trigger"
                  onClick={() => setAccountMenuOpen((prev) => !prev)}
                  aria-haspopup="menu"
                  aria-expanded={accountMenuOpen}
                  title={account.email}
                >
                  <User size={15} />
                  <span className="account-email">{account.email}</span>
                  <ChevronDown size={14} className="account-menu-chevron" />
                </button>

                {accountMenuOpen && (
                  <div className="account-menu-dropdown" role="menu">
                    <div className="account-menu-header">
                      <span className="account-menu-label">Аккаунт</span>
                      <span className="account-menu-email">{account.email}</span>
                    </div>
                    <div className="account-menu-divider" />
                    <button
                      type="button"
                      role="menuitem"
                      className="account-menu-item"
                      disabled={logoutMutation.isPending}
                      onClick={() => {
                        setAccountMenuOpen(false);
                        logoutMutation.mutate();
                      }}
                    >
                      <LogOut size={15} />
                      <span>Выйти</span>
                    </button>
                    <button
                      type="button"
                      role="menuitem"
                      className="account-menu-item account-menu-item-danger"
                      onClick={() => {
                        setAccountMenuOpen(false);
                        deleteAccountMutation.reset();
                        setDeletePassword('');
                        setShowDeleteAccountModal(true);
                      }}
                    >
                      <Trash2 size={15} />
                      <span>Удалить аккаунт</span>
                    </button>
                  </div>
                )}
              </div>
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
        {toggleWalletMutation.isError && (
          <div className="state-box state-error state-dismissible app-error-banner" role="alert">
            <span>
              Не удалось обновить «Мои карты»:{' '}
              {(toggleWalletMutation.error as Error).message}
            </span>
            <button
              type="button"
              className="state-close-btn"
              onClick={() => toggleWalletMutation.reset()}
              aria-label="Скрыть ошибку"
            >
              <X size={15} />
            </button>
          </div>
        )}
        <div key={activeTab} className="screen-enter">
          {activeTab === 'calc' && (
            <QuickCalcScreen
              isAuthenticated={Boolean(account)}
              myCardsCount={myCards.length}
              onOpenCard={setSelectedCardId}
              onGoToMyCards={() => {
                if (!account) {
                  setAuthModalMode('login');
                  return;
                }
                setActiveTab('my-cards');
              }}
            />
          )}

          {activeTab === 'my-cards' && account && (
            <MyCardsScreen onOpenCard={setSelectedCardId} />
          )}

          {activeTab === 'catalog' && (
            <CatalogScreen
              userCardIds={userCardIds}
              onOpenCard={setSelectedCardId}
              onToggleWallet={handleToggleWallet}
            />
          )}
        </div>
      </main>

      {selectedCardId && (
        <CardDetailModal
          cardId={selectedCardId}
          isUserCard={userCardIds.has(selectedCardId)}
          onClose={() => setSelectedCardId(null)}
          onToggleWallet={handleToggleWallet}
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

            <form
              className="modal-body"
              onSubmit={(e) => {
                e.preventDefault();
                if (deletePassword && !deleteAccountMutation.isPending) {
                  deleteAccountMutation.mutate(deletePassword);
                }
              }}
            >
              <p className="delete-account-warning">
                Аккаунт, все добавленные карты, выбранные категории, лимиты и
                история покупок будут удалены безвозвратно. Для подтверждения
                введите текущий пароль.
              </p>

              <label className="field-group">
                <span className="field-label">Текущий пароль</span>
                <input
                  type="password"
                  className="text-input"
                  value={deletePassword}
                  onChange={(e) => setDeletePassword(e.target.value)}
                  placeholder="Введите пароль"
                  autoComplete="current-password"
                  required
                  disabled={deleteAccountMutation.isPending}
                />
              </label>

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
                  onClick={() => {
                    setDeletePassword('');
                    setShowDeleteAccountModal(false);
                  }}
                >
                  Отмена
                </button>
                <button
                  type="submit"
                  className="btn btn-danger"
                  disabled={!deletePassword || deleteAccountMutation.isPending}
                >
                  <Trash2 size={15} />{' '}
                  {deleteAccountMutation.isPending
                    ? 'Удаляем...'
                    : 'Да, удалить аккаунт'}
                </button>
              </div>
            </form>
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
            setViewMode('app');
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
