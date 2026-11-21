import type { CSSProperties } from 'react';
import { Calculator, CreditCard, LogIn, ShieldCheck, UserPlus } from 'lucide-react';
import { CardCover } from '../components/CardCover';

interface LandingScreenProps {
  onLogin: () => void;
  onRegister: () => void;
  onGuestExplore: () => void;
}

const SHOWCASE_CARDS = [
  { slug: 'sberkarta', bankSlug: 'sber', cardName: 'СберКарта', bankName: 'Сбербанк' },
  { slug: 'tbank-black', bankSlug: 't-bank', cardName: 'Black', bankName: 'Т-Банк' },
  { slug: 'apelsinovaya-x5', bankSlug: 'alfa', cardName: 'Апельсиновая карта', bankName: 'Альфа-Банк' },
  { slug: 'ozon-karta', bankSlug: 'ozon', cardName: 'Ozon Карта', bankName: 'Ozon Банк' },
  { slug: 'yandex-pay', bankSlug: 'yandex', cardName: 'Пэй', bankName: 'Яндекс Банк' },
  { slug: 'alfa-karta', bankSlug: 'alfa', cardName: 'Альфа-Карта', bankName: 'Альфа-Банк' },
  { slug: 'wb-bank-card', bankSlug: 'wb', cardName: 'WB Карта', bankName: 'Wildberries Банк' },
  { slug: 'vtb-karta', bankSlug: 'vtb', cardName: 'Карта для жизни', bankName: 'ВТБ' },
  { slug: 'raiffeisen-cashback', bankSlug: 'raiffeisen', cardName: 'Кэшбэк-карта', bankName: 'Райффайзенбанк' },
  { slug: 'mts-dengi', bankSlug: 'mts', cardName: 'МТС Деньги', bankName: 'МТС Банк' },
] as const;

export function LandingScreen({ onLogin, onRegister, onGuestExplore }: LandingScreenProps) {
  const angleStep = 360 / SHOWCASE_CARDS.length;

  return (
    <div className="landing-shell">
      <div className="landing-ambient" aria-hidden="true" />

      <header className="landing-header">
        <div className="landing-header-inner">
          <div className="brand">
            <div className="brand-logo">
              <img src="/logo.svg" alt="Кэшбекер" />
            </div>
            <div>
              <div className="brand-name">Кэшбекер</div>
              <div className="brand-sub">Умный выбор карты для покупки</div>
            </div>
          </div>
        </div>
      </header>

      <main className="landing-main">
        <section className="landing-hero">
          <div className="landing-copy">
            <h1 className="landing-title">
              Выбирайте самую выгодную карту{' '}
              <span className="landing-title-accent">за пару секунд</span>
            </h1>

            <p className="landing-subtitle">
              Добавьте свои банковские карты, укажите сумму и категорию покупки — Кэшбекер сразу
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
              <button
                type="button"
                className="btn btn-ghost landing-cta landing-cta-guest"
                onClick={onGuestExplore}
              >
                <Calculator size={17} />
                Рассчитать без входа
              </button>
            </div>
          </div>

          <div className="landing-visual" aria-hidden="true">
            <div className="landing-showcase">
              <div className="landing-wheel-halo" />
              <div className="landing-wheel">
                {SHOWCASE_CARDS.map((card, index) => (
                  <div
                    key={card.slug}
                    className="landing-wheel-slot"
                    style={{ '--slot-angle': `${index * angleStep}deg` } as CSSProperties}
                  >
                    <div className="landing-wheel-card">
                      <CardCover
                        slug={card.slug}
                        bankSlug={card.bankSlug}
                        cardName={card.cardName}
                        bankName={card.bankName}
                        size="md"
                      />
                    </div>
                  </div>
                ))}
              </div>
              <div className="landing-wheel-center">
                <img src="/logo.svg" alt="Кэшбекер" />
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
