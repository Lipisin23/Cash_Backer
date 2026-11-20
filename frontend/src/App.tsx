import { useMemo, useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Calculator, CreditCard, Wallet } from 'lucide-react';
import { apiClient } from './api/client';
import { CardDetailModal } from './components/CardDetailModal';
import { CatalogScreen } from './screens/CatalogScreen';
import { MyCardsScreen } from './screens/MyCardsScreen';
import { QuickCalcScreen } from './screens/QuickCalcScreen';

type ActiveTab = 'calc' | 'my-cards' | 'catalog';

export function App() {
  const queryClient = useQueryClient();
  const [activeTab, setActiveTab] = useState<ActiveTab>('calc');
  const [selectedCardId, setSelectedCardId] = useState<string | null>(null);

  const { data: myCards = [] } = useQuery({
    queryKey: ['my-cards'],
    queryFn: () => apiClient.getMyCards(),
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

  return (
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
    </div>
  );
}

export default App;
