import { Calculator, CreditCard, LogIn, ShieldCheck, Sparkles, UserPlus } from 'lucide-react';
import { CardCover } from '../components/CardCover';

interface LandingScreenProps {
  onLogin: () => void;
  onRegister: () => void;
}

export function LandingScreen({ onLogin, onRegister }: LandingScreenProps) {
  return (
    <div className="landing-shell">
      <div className="landing-ambient" aria-hidden="true" />

      <header className="landing-header">
        <div className="landing-header-inner">
          <div className="brand">
            <div className="brand-logo">₽</div>
            <div>
              <div className="brand-name">Советник</div>
              <div className="brand-sub">Умный выбор карты для покупки</div>
            </div>
          </div>

          <div className="landing-header-actions">
            <button type="button" className="btn btn-outline btn-sm" onClick={onLogin}>
              <LogIn size={14} /> Войти
            </button>
          </div>
        </div>
      </header>

      <main className="landing-main">
        <section className="landing-hero">
          <div className="landing-copy">
            <div className="landing-badge">
              <Sparkles size={14} />
              Кэшбэк-советник в рублях
            </div>

            <h1 className="landing-title">
              Выбирайте самую выгодную карту{' '}
              <span className="landing-title-accent">за пару секунд</span>
            </h1>

            <p className="landing-subtitle">
              Добавьте свои банковские карты, укажите сумму и категорию покупки — Советник сразу
              покажет, какой картой платить выгоднее с учётом реальных лимитов.
            </p>

            <div className="landing-actions">
              <button type="button" className="btn btn-primary landing-cta" onClick={onLogin}>
                <LogIn size={17} />
                Войти
              </button>
              <button
                type="button"
                className="btn btn-outline landing-cta landing-cta-secondary"
                onClick={onRegister}
              >
                <UserPlus size={17} />
                Зарегистрироваться
              </button>
            </div>
          </div>

          <div className="landing-visual" aria-hidden="true">
            <div className="landing-showcase">
              <div className="landing-cards-stack">
                <div className="landing-card-item landing-card-1">
                  <CardCover slug="sberkarta" bankSlug="sber" cardName="СберКарта" bankName="Сбербанк" size="lg" />
                </div>
                <div className="landing-card-item landing-card-2">
                  <CardCover slug="tbank-black" bankSlug="tbank" cardName="Black" bankName="Т-Банк" size="lg" />
                </div>
                <div className="landing-card-item landing-card-3">
                  <CardCover slug="ozon-karta" bankSlug="ozon" cardName="Ozon Карта" bankName="Ozon Банк" size="lg" />
                </div>
                <div className="landing-card-item landing-card-4">
                  <CardCover
                    slug="apelsinovaya-x5"
                    bankSlug="alfa"
                    cardName="Апельсиновая карта"
                    bankName="Альфа-Банк"
                    size="lg"
                  />
                </div>
              </div>

              <div className="landing-float-pill">
                <span className="landing-float-dot" />
                <div>
                  <div className="landing-float-label">Рекомендация на кассе</div>
                  <div className="landing-float-value">+750 ₽ кэшбэка</div>
                </div>
              </div>
            </div>
          </div>
        </section>

        <section className="landing-features" aria-label="Преимущества">
          <div className="landing-feature-card">
            <div className="landing-feature-icon">
              <Calculator size={18} />
            </div>
            <div>
              <h2 className="landing-feature-title">Расчёт в реальных рублях</h2>
              <p className="landing-feature-text">
                Не только проценты, но и точная сумма возврата с учётом ограничений по категории.
              </p>
            </div>
          </div>

          <div className="landing-feature-card">
            <div className="landing-feature-icon">
              <CreditCard size={18} />
            </div>
            <div>
              <h2 className="landing-feature-title">Контроль лимитов карт</h2>
              <p className="landing-feature-text">
                Отмечайте покупки и следите, сколько кэшбэка осталось до месячного потолка.
              </p>
            </div>
          </div>

          <div className="landing-feature-card">
            <div className="landing-feature-icon">
              <ShieldCheck size={18} />
            </div>
            <div>
              <h2 className="landing-feature-title">Доступ с любого устройства</h2>
              <p className="landing-feature-text">
                Кошелёк, выбранные категории и история лимитов сохраняются в вашем аккаунте.
              </p>
            </div>
          </div>
        </section>
      </main>
    </div>
  );
}
