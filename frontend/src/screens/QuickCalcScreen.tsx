import {
  useEffect,
  useLayoutEffect,
  useMemo,
  useRef,
  useState,
  type CSSProperties,
} from 'react';
import {
  keepPreviousData,
  useMutation,
  useQuery,
  useQueryClient,
} from '@tanstack/react-query';
import {
  AlertTriangle,
  ArrowRight,
  CheckCircle2,
  ChevronDown,
  ChevronLeft,
  ChevronRight,
  ExternalLink,
  Loader2,
  Mic,
  Search,
  Sparkles,
  Square,
  Store,
  X,
} from 'lucide-react';
import { apiClient } from '../api/client';
import { BankLogo } from '../components/BankLogo';
import { CardCover } from '../components/CardCover';
import { CategoryIcon } from '../components/CategoryIcon';
import {
  MERCHANTS,
  normalizeSearchText,
  type MerchantPreset,
} from '../data/merchants';
import type {
  BetterCatalogOffer,
  RecommendationItem,
  VoiceParseResponse,
} from '../types/api';
import {
  formatPercent,
  formatRub,
  sanitizeHttpUrl,
  sanitizeMoneyInput,
} from '../utils/format';
import {
  canRecordAudio,
  startVoiceRecording,
  type VoiceRecordingHandle,
} from '../utils/voiceRecorder';

interface QuickCalcScreenProps {
  isAuthenticated: boolean;
  myCardsCount: number;
  onOpenCard: (cardId: string) => void;
  onGoToMyCards: () => void;
}

const AMOUNT_PRESETS = ['500', '2500', '5000', '10000'];

function formatTopHeading(
  count: number,
  scope: 'my_cards' | 'all'
): string {
  if (count <= 0) {
    return scope === 'all' ? 'Карты каталога для оплаты' : 'Ваши карты для оплаты';
  }
  if (count === 1) {
    return scope === 'all' ? 'Лучшая карта каталога' : 'Лучшая карта для оплаты';
  }
  return scope === 'all'
    ? 'Топ карт каталога с кэшбэком'
    : 'Ваши карты с кэшбэком';
}

export function QuickCalcScreen({
  isAuthenticated,
  myCardsCount,
  onOpenCard,
  onGoToMyCards,
}: QuickCalcScreenProps) {
  const queryClient = useQueryClient();
  const [selectedCategory, setSelectedCategory] = useState<string>('SUPERMARKETS');
  const [merchantSearch, setMerchantSearch] = useState<string>('');
  const [merchantDropdownOpen, setMerchantDropdownOpen] = useState<boolean>(false);
  const [activeMerchantIdx, setActiveMerchantIdx] = useState<number>(0);
  const [selectedMerchant, setSelectedMerchant] = useState<MerchantPreset | null>(null);
  const merchantSearchRef = useRef<HTMLDivElement>(null);
  const [amountInput, setAmountInput] = useState<string>('');
  const [committedAmount, setCommittedAmount] = useState<string>('0.00');
  const [showZeroCards, setShowZeroCards] = useState<boolean>(false);
  const [showAllTop, setShowAllTop] = useState<boolean>(false);
  const [activeSlide, setActiveSlide] = useState<number>(0);
  const [paidFeedback, setPaidFeedback] = useState<string | null>(null);
  const [isRecording, setIsRecording] = useState<boolean>(false);
  const [recordSeconds, setRecordSeconds] = useState<number>(0);
  const [voiceLevel, setVoiceLevel] = useState<number>(0);
  const [voiceResult, setVoiceResult] = useState<VoiceParseResponse | null>(null);
  const [voiceError, setVoiceError] = useState<string | null>(null);

  const calcPanelRef = useRef<HTMLElement>(null);
  const resultsSectionRef = useRef<HTMLElement>(null);
  const carouselRef = useRef<HTMLDivElement>(null);
  const prevResultsFirstRef = useRef<boolean>(false);
  const lastPanelTopRef = useRef<number | null>(null);
  const programmaticTargetRef = useRef<number | null>(null);
  const scrollResetTimerRef = useRef<number | null>(null);
  const recordingRef = useRef<VoiceRecordingHandle | null>(null);
  const recordIntervalRef = useRef<number | null>(null);

  useEffect(() => {
    if (!merchantDropdownOpen) return;
    const handlePointerDown = (event: MouseEvent) => {
      if (
        merchantSearchRef.current &&
        !merchantSearchRef.current.contains(event.target as Node)
      ) {
        setMerchantDropdownOpen(false);
      }
    };
    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape') {
        setMerchantDropdownOpen(false);
      }
    };
    document.addEventListener('mousedown', handlePointerDown);
    document.addEventListener('keydown', handleKeyDown);
    return () => {
      document.removeEventListener('mousedown', handlePointerDown);
      document.removeEventListener('keydown', handleKeyDown);
    };
  }, [merchantDropdownOpen]);

  const effectiveScope: 'my_cards' | 'all' =
    !isAuthenticated || myCardsCount === 0 ? 'all' : 'my_cards';

  const { data: categories = [] } = useQuery({
    queryKey: ['categories'],
    queryFn: () => apiClient.getCategories(),
  });

  const { data: allCards = [] } = useQuery({
    queryKey: ['cards'],
    queryFn: () => apiClient.getCards(),
    staleTime: 5 * 60 * 1000,
  });

  const cardsById = useMemo(
    () => new Map(allCards.map((c) => [c.id, c])),
    [allCards]
  );

  const normalizedAmount = useMemo(() => {
    const cleaned = amountInput.replace(/\s+/g, '').replace(',', '.');
    if (!cleaned || !/^\d+(\.\d{0,2})?$/.test(cleaned)) {
      return '0.00';
    }
    return cleaned.endsWith('.') ? cleaned.slice(0, -1) : cleaned;
  }, [amountInput]);

  useEffect(() => {
    if (Number(normalizedAmount) <= 0) {
      setCommittedAmount('0.00');
      return;
    }
    if (normalizedAmount === committedAmount) {
      return;
    }
    const timer = window.setTimeout(() => {
      if (calcPanelRef.current) {
        lastPanelTopRef.current = calcPanelRef.current.getBoundingClientRect().top;
      }
      setCommittedAmount(normalizedAmount);
    }, 650);
    return () => window.clearTimeout(timer);
  }, [normalizedAmount, committedAmount]);

  const commitAmountNow = (nextAmount: string) => {
    if (calcPanelRef.current) {
      lastPanelTopRef.current = calcPanelRef.current.getBoundingClientRect().top;
    }
    setCommittedAmount(Number(nextAmount) > 0 ? nextAmount : '0.00');
  };

  const {
    data: recommendation,
    isFetching,
    error,
  } = useQuery({
    queryKey: ['recommendations', selectedCategory, committedAmount, effectiveScope],
    queryFn: () =>
      apiClient.getRecommendations({
        category_code: selectedCategory,
        amount_rub: committedAmount,
        scope: effectiveScope,
      }),
    enabled: Number(committedAmount) > 0,
    placeholderData: keepPreviousData,
  });

  const isResultsFirst =
    Number(committedAmount) > 0 && Boolean(recommendation || error);

  useLayoutEffect(() => {
    const prev = prevResultsFirstRef.current;
    prevResultsFirstRef.current = isResultsFirst;
    if (prev === isResultsFirst) return;

    const panel = calcPanelRef.current;
    const oldTop = lastPanelTopRef.current;
    if (panel && oldTop !== null && !window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
      const newTop = panel.getBoundingClientRect().top;
      const deltaY = oldTop - newTop;
      if (Math.abs(deltaY) > 4) {
        panel.animate(
          [
            { transform: `translateY(${deltaY}px)` },
            { transform: 'translateY(0)' },
          ],
          { duration: 480, easing: 'cubic-bezier(0.22, 1, 0.36, 1)' }
        );
      }
    }

    if (
      isResultsFirst &&
      resultsSectionRef.current &&
      !window.matchMedia('(prefers-reduced-motion: reduce)').matches
    ) {
      resultsSectionRef.current.animate(
        [
          { opacity: 0, transform: 'translateY(-18px)' },
          { opacity: 1, transform: 'translateY(0)' },
        ],
        { duration: 420, easing: 'cubic-bezier(0.22, 1, 0.36, 1)' }
      );
      if (window.scrollY > 40) {
        window.scrollTo({ top: 0, behavior: 'smooth' });
      }
    }
  }, [isResultsFirst]);

  useEffect(() => {
    programmaticTargetRef.current = null;
    setActiveSlide(0);
    setShowZeroCards(false);
    setShowAllTop(false);
    if (carouselRef.current) {
      carouselRef.current.scrollTo({ left: 0, behavior: 'auto' });
    }
  }, [recommendation?.calculated_at, selectedCategory, committedAmount, effectiveScope]);

  useEffect(() => {
    return () => {
      if (scrollResetTimerRef.current !== null) {
        window.clearTimeout(scrollResetTimerRef.current);
      }
      if (recordIntervalRef.current !== null) {
        window.clearInterval(recordIntervalRef.current);
      }
      recordingRef.current?.cancel();
      recordingRef.current = null;
    };
  }, []);

  const applyVoiceResult = (parsed: VoiceParseResponse) => {
    setVoiceError(null);
    setVoiceResult(parsed);

    if (parsed.merchant_id) {
      const matched = MERCHANTS.find((m) => m.id === parsed.merchant_id);
      if (matched) {
        setSelectedMerchant(matched);
        setMerchantSearch(matched.name);
        setSelectedCategory(matched.categoryCode);
        setMerchantDropdownOpen(false);
      }
    } else if (parsed.category_code) {
      setSelectedMerchant(null);
      setMerchantSearch('');
      setSelectedCategory(parsed.category_code);
      setMerchantDropdownOpen(false);
    }

    if (parsed.amount_rub) {
      setAmountInput(parsed.amount_rub);
      commitAmountNow(parsed.amount_rub);
    } else if (Number(normalizedAmount) > 0) {
      commitAmountNow(normalizedAmount);
    }
  };

  const voiceAudioMutation = useMutation({
    mutationFn: (audioBlob: Blob) => apiClient.parseVoiceAudio(audioBlob),
    onSuccess: applyVoiceResult,
    onError: (err) => {
      setVoiceError((err as Error).message);
    },
  });

  const stopRecordingTimer = () => {
    if (recordIntervalRef.current !== null) {
      window.clearInterval(recordIntervalRef.current);
      recordIntervalRef.current = null;
    }
  };

  const finishVoiceRecording = async () => {
    const handle = recordingRef.current;
    recordingRef.current = null;
    stopRecordingTimer();
    setIsRecording(false);
    setVoiceLevel(0);
    if (!handle) return;
    try {
      const wavBlob = await handle.stop();
      voiceAudioMutation.mutate(wavBlob);
    } catch (err) {
      setVoiceError((err as Error).message);
    }
  };

  const cancelVoiceRecording = () => {
    const handle = recordingRef.current;
    recordingRef.current = null;
    stopRecordingTimer();
    setIsRecording(false);
    setVoiceLevel(0);
    handle?.cancel();
  };

  const handleVoiceButtonClick = async () => {
    if (voiceAudioMutation.isPending) return;
    if (isRecording) {
      await finishVoiceRecording();
      return;
    }

    setVoiceError(null);
    if (!canRecordAudio()) {
      setVoiceError(
        'Микрофон доступен только на localhost или HTTPS-соединении.'
      );
      return;
    }

    try {
      const handle = await startVoiceRecording((level) => setVoiceLevel(level));
      recordingRef.current = handle;
      setIsRecording(true);
      setRecordSeconds(0);
      stopRecordingTimer();
      let elapsed = 0;
      recordIntervalRef.current = window.setInterval(() => {
        elapsed += 1;
        setRecordSeconds(elapsed);
        if (elapsed >= 20) {
          void finishVoiceRecording();
        }
      }, 1000);
    } catch (err) {
      const msg = (err as Error).message;
      setVoiceError(
        msg.toLowerCase().includes('denied') || msg.toLowerCase().includes('permission')
          ? 'Доступ к микрофону запрещён в браузере - разрешите доступ к микрофону.'
          : msg
      );
    }
  };

  const recordMutation = useMutation({
    mutationFn: (item: RecommendationItem) =>
      apiClient.recordPurchase({
        card_id: item.card_id,
        category_code: selectedCategory,
        amount_rub: committedAmount,
        cashback_rub: item.cashback_rub,
      }),
    onSuccess: (_data, item) => {
      queryClient.invalidateQueries({ queryKey: ['my-cards'] });
      queryClient.invalidateQueries({ queryKey: ['recommendations'] });
      queryClient.invalidateQueries({ queryKey: ['stats'] });
      setPaidFeedback(
        `Покупка записана: ${item.card_name} (+${item.cashback_rub} ₽ учтены в лимите)`
      );
      window.setTimeout(() => setPaidFeedback(null), 4000);
    },
  });

  const categoryByCode = useMemo(() => {
    return new Map(categories.map((c) => [c.code, c]));
  }, [categories]);

  const matchingMerchants = useMemo(() => {
    const q = normalizeSearchText(merchantSearch);
    if (!q) {
      return MERCHANTS.slice(0, 8);
    }
    const startsWith: MerchantPreset[] = [];
    const contains: MerchantPreset[] = [];
    for (const merchant of MERCHANTS) {
      const nameNorm = normalizeSearchText(merchant.name);
      const catNameNorm = normalizeSearchText(
        categoryByCode.get(merchant.categoryCode)?.name ?? ''
      );
      const aliases = (merchant.aliases ?? []).map(normalizeSearchText);

      if (nameNorm.startsWith(q) || aliases.some((a) => a.startsWith(q))) {
        startsWith.push(merchant);
      } else if (
        nameNorm.includes(q) ||
        catNameNorm.includes(q) ||
        aliases.some((a) => a.includes(q))
      ) {
        contains.push(merchant);
      }
    }
    return [...startsWith, ...contains].slice(0, 8);
  }, [merchantSearch, categoryByCode]);

  const handleSelectMerchant = (merchant: MerchantPreset) => {
    setSelectedCategory(merchant.categoryCode);
    setSelectedMerchant(merchant);
    setMerchantSearch(merchant.name);
    setMerchantDropdownOpen(false);
    setActiveMerchantIdx(0);
  };

  const positiveResults = useMemo(() => {
    if (!recommendation) return [];
    return recommendation.all_results.filter((item) => Number(item.cashback_rub) > 0);
  }, [recommendation]);

  const zeroResults = useMemo(() => {
    if (!recommendation) return [];
    return recommendation.all_results.filter((item) => Number(item.cashback_rub) <= 0);
  }, [recommendation]);

  const betterOffer =
    Number(committedAmount) > 0
      ? recommendation?.better_catalog_offer ?? null
      : null;

  type TopSlide =
    | { kind: 'rec'; item: RecommendationItem }
    | { kind: 'offer'; offer: BetterCatalogOffer };

  const topSlides: TopSlide[] = useMemo(() => {
    const slides: TopSlide[] = positiveResults.map((item) => ({
      kind: 'rec',
      item,
    }));
    if (betterOffer) {
      const insertAt = slides.length > 0 ? 1 : 0;
      slides.splice(insertAt, 0, { kind: 'offer', offer: betterOffer });
    }
    return slides;
  }, [positiveResults, betterOffer]);

  const TOP_INITIAL_LIMIT = 3;
  const hasMoreTop = topSlides.length > TOP_INITIAL_LIMIT && !showAllTop;
  const visibleSlides = hasMoreTop ? topSlides.slice(0, TOP_INITIAL_LIMIT) : topSlides;

  const scrollToSlide = (index: number, totalCount = visibleSlides.length) => {
    const track = carouselRef.current;
    if (!track || totalCount <= 0) return;
    const bounded = Math.max(0, Math.min(index, totalCount - 1));
    const child = track.children[bounded] as HTMLElement | undefined;
    if (child) {
      programmaticTargetRef.current = bounded;
      if (scrollResetTimerRef.current !== null) {
        window.clearTimeout(scrollResetTimerRef.current);
      }
      scrollResetTimerRef.current = window.setTimeout(() => {
        programmaticTargetRef.current = null;
      }, 450);
      setActiveSlide(bounded);
      const maxScroll = Math.max(0, track.scrollWidth - track.clientWidth);
      const targetLeft = Math.min(child.offsetLeft - track.offsetLeft, maxScroll);
      track.scrollTo({ left: targetLeft, behavior: 'smooth' });
    }
  };

  const handleShowAllTop = () => {
    const nextIndex = visibleSlides.length;
    setShowAllTop(true);
    window.requestAnimationFrame(() => {
      scrollToSlide(nextIndex, topSlides.length);
    });
  };

  const handleCarouselScroll = () => {
    const track = carouselRef.current;
    if (!track || visibleSlides.length === 0) return;

    if (programmaticTargetRef.current !== null) {
      const targetIdx = programmaticTargetRef.current;
      const targetEl = track.children[targetIdx] as HTMLElement | undefined;
      const maxScroll = Math.max(0, track.scrollWidth - track.clientWidth);
      const targetLeft = targetEl
        ? Math.min(targetEl.offsetLeft - track.offsetLeft, maxScroll)
        : 0;
      if (Math.abs(track.scrollLeft - targetLeft) < 6) {
        programmaticTargetRef.current = null;
      }
      return;
    }

    const scrollLeft = track.scrollLeft;
    let closestIdx = 0;
    let minDiff = Infinity;
    const cardCount = Math.min(visibleSlides.length, track.children.length);
    for (let i = 0; i < cardCount; i++) {
      const child = track.children[i] as HTMLElement;
      const diff = Math.abs(child.offsetLeft - track.offsetLeft - scrollLeft);
      if (diff < minDiff) {
        minDiff = diff;
        closestIdx = i;
      }
    }
    if (closestIdx !== activeSlide) {
      setActiveSlide(closestIdx);
    }
  };

  const renderRecCard = (item: RecommendationItem) => (
    <article
      key={item.card_id}
      className={`rec-card ${item.rank === 1 ? 'rank-1' : ''}`}
    >
      <div className="rec-card-top">
        <span className={`rank-badge rank-${item.rank}`}>
          {item.rank === 1 ? 'Лучший выбор' : `${item.rank} место`}
        </span>
        <div className="rec-badges">
          {effectiveScope === 'all' && item.is_user_card && (
            <span className="badge badge-wallet">В кошельке</span>
          )}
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
        <div className="rec-card-identity-text">
          <div className="bank-pill">
            <BankLogo
              bankSlug={item.bank_slug}
              bankName={item.bank_name}
              accentColor={item.bank_accent}
              size={18}
            />
            {item.bank_name}
          </div>
          <h3 className="rec-card-name">{item.card_name}</h3>
        </div>
        <button
          type="button"
          className="rec-card-cover-btn"
          onClick={() => onOpenCard(item.card_id)}
          aria-label={`Открыть условия карты ${item.card_name}`}
          title="Условия карты"
        >
          <CardCover
            slug={item.card_slug}
            bankSlug={item.bank_slug}
            cardName={item.card_name}
            bankName={item.bank_name}
            size="sm"
          />
        </button>
      </div>

      <div className="rec-payout">
        <div className="payout-amount">+{formatRub(item.cashback_rub)}</div>
        <div className="payout-rate">
          {formatPercent(item.applied_rate_percent)} ·{' '}
          {item.is_cash_rub ? 'рублями' : item.reward_label}
        </div>
      </div>

      <p className="rec-explanation">{item.explanation}</p>

      <div className="rec-card-actions">
        <button
          type="button"
          className="btn btn-outline btn-sm"
          onClick={() => onOpenCard(item.card_id)}
        >
          Условия карты
        </button>
        {item.is_user_card ? (
          <button
            type="button"
            className="btn btn-primary btn-sm"
            disabled={recordMutation.isPending || Number(item.cashback_rub) <= 0}
            onClick={() => recordMutation.mutate(item)}
            title="Зафиксировать покупку и обновить остаток лимита"
          >
            Оплатил этой картой
          </button>
        ) : (
          sanitizeHttpUrl(item.apply_url) && (
            <a
              className="btn btn-primary btn-sm"
              href={sanitizeHttpUrl(item.apply_url)}
              target="_blank"
              rel="noopener noreferrer"
            >
              Оформить <ExternalLink size={13} />
            </a>
          )
        )}
      </div>
    </article>
  );

  const renderOfferCard = (offer: BetterCatalogOffer) => {
    const matchedCard = cardsById.get(offer.card_id);
    const applyHref = sanitizeHttpUrl(offer.apply_url);
    const hasTopCards = positiveResults.length > 0;

    return (
      <article
        key={`offer-${offer.card_id}`}
        className="rec-card rec-card-offer"
      >
        <div className="rec-card-top">
          <span className="rank-badge rank-offer">
            <Sparkles size={12} /> Рекомендация
          </span>
          {hasTopCards && Number(offer.delta_rub) > 0 && (
            <div className="rec-badges">
              <span className="badge badge-offer-delta">
                Выгоднее на +{formatRub(offer.delta_rub)}
              </span>
            </div>
          )}
        </div>

        <div className="rec-card-identity">
          <div className="rec-card-identity-text">
            <div className="bank-pill">
              <BankLogo
                bankSlug={matchedCard?.bank.slug}
                bankName={offer.bank_name}
                accentColor={matchedCard?.bank.accent_color}
                size={18}
              />
              {offer.bank_name}
            </div>
            <h3 className="rec-card-name">{offer.card_name}</h3>
          </div>
          <button
            type="button"
            className="rec-card-cover-btn"
            onClick={() => onOpenCard(offer.card_id)}
            aria-label={`Открыть условия карты ${offer.card_name}`}
            title="Условия карты"
          >
            <CardCover
              slug={matchedCard?.slug}
              bankSlug={matchedCard?.bank.slug}
              cardName={offer.card_name}
              bankName={offer.bank_name}
              size="sm"
            />
          </button>
        </div>

        <div className="rec-payout">
          <div className="payout-amount">+{formatRub(offer.cashback_rub)}</div>
          <div className="payout-rate">
            {formatPercent(offer.applied_rate_percent)} ·{' '}
            {matchedCard
              ? matchedCard.is_cash_rub
                ? 'рублями'
                : matchedCard.reward_label
              : 'из каталога'}
          </div>
        </div>

        <p className="rec-explanation">
          {hasTopCards
            ? `Вернёт на ${formatRub(offer.delta_rub)} больше лучшей вашей карты в этой категории`
            : 'Подойдёт для этой покупки - доступна в каталоге'}
        </p>

        <div className="rec-card-actions">
          <button
            type="button"
            className="btn btn-outline btn-sm"
            onClick={() => onOpenCard(offer.card_id)}
          >
            Условия карты
          </button>
          {applyHref && (
            <a
              className="btn btn-primary btn-sm"
              href={applyHref}
              target="_blank"
              rel="noopener noreferrer"
            >
              Оформить <ExternalLink size={13} />
            </a>
          )}
        </div>
      </article>
    );
  };

  return (
    <div className={`screen-stack calc-stack ${isResultsFirst ? 'is-results-first' : ''}`}>
      {/* Экран 1: Фильтры расчёта (при вводе суммы плавно уезжают под результаты) */}
      <section ref={calcPanelRef} className="panel calc-panel">
        <div className="panel-head">
          <div>
            <h1 className="section-title">Какую карту достать на кассе?</h1>
            <p className="section-subtitle">
              {effectiveScope === 'my_cards'
                ? 'Выберите магазин, сумму или просто скажите голосом - подскажем лучшую вашу карту.'
                : 'Выберите магазин, сумму или просто скажите голосом - подскажем лучшие карты каталога.'}
            </p>
          </div>
        </div>

        <div className="voice-assistant-box">
          <div className="voice-assistant-controls">
            <button
              type="button"
              className={`voice-mic-btn ${
                isRecording
                  ? 'is-recording'
                  : voiceAudioMutation.isPending
                    ? 'is-processing'
                    : ''
              }`}
              disabled={voiceAudioMutation.isPending}
              onClick={() => void handleVoiceButtonClick()}
              style={
                isRecording
                  ? ({ '--voice-level': voiceLevel } as CSSProperties)
                  : undefined
              }
            >
              {voiceAudioMutation.isPending ? (
                <>
                  <Loader2 size={19} className="voice-spin" />
                  <span>Распознаю речь...</span>
                </>
              ) : isRecording ? (
                <>
                  <Square size={16} fill="currentColor" />
                  <span>
                    Готово · 0:{String(recordSeconds).padStart(2, '0')}
                  </span>
                </>
              ) : (
                <>
                  <Mic size={19} />
                  <span>Сказать голосом</span>
                </>
              )}
            </button>

            {isRecording && (
              <button
                type="button"
                className="btn btn-outline voice-cancel-btn"
                onClick={cancelVoiceRecording}
              >
                Отмена
              </button>
            )}
          </div>

          {!isRecording && (
            <div className="voice-hint-text">
              Например: «Привет, я в Магните, чек на 500 ₽»
            </div>
          )}

          {voiceError && (
            <div className="state-box state-error state-dismissible" role="alert">
              <span>{voiceError}</span>
              <button
                type="button"
                className="state-close-btn"
                onClick={() => setVoiceError(null)}
                aria-label="Скрыть ошибку голосового ввода"
              >
                <X size={15} />
              </button>
            </div>
          )}
        </div>

        <div className="calc-grid">
          <div className="calc-block">
            <div className="block-label-row">
              <label className="field-label" htmlFor="merchant-search">
                1. Категория или магазин
              </label>
              <div className="merchant-search-wrap" ref={merchantSearchRef}>
                <div className="search-inline merchant-search-box">
                  <Search size={14} />
                  <input
                    id="merchant-search"
                    type="text"
                    placeholder="Магазин, АЗС, кафе..."
                    value={merchantSearch}
                    autoComplete="off"
                    aria-expanded={merchantDropdownOpen}
                    aria-controls="merchant-search-listbox"
                    onFocus={() => {
                      setMerchantDropdownOpen(true);
                      setActiveMerchantIdx(0);
                    }}
                    onChange={(e) => {
                      const val = e.target.value;
                      setMerchantSearch(val);
                      if (selectedMerchant && val !== selectedMerchant.name) {
                        setSelectedMerchant(null);
                      }
                      setMerchantDropdownOpen(true);
                      setActiveMerchantIdx(0);
                    }}
                    onKeyDown={(e) => {
                      if (!merchantDropdownOpen && e.key === 'ArrowDown') {
                        setMerchantDropdownOpen(true);
                        return;
                      }
                      if (!merchantDropdownOpen || matchingMerchants.length === 0) {
                        return;
                      }
                      if (e.key === 'ArrowDown') {
                        e.preventDefault();
                        setActiveMerchantIdx((i) =>
                          Math.min(i + 1, matchingMerchants.length - 1)
                        );
                      } else if (e.key === 'ArrowUp') {
                        e.preventDefault();
                        setActiveMerchantIdx((i) => Math.max(i - 1, 0));
                      } else if (e.key === 'Enter') {
                        e.preventDefault();
                        const target =
                          matchingMerchants[activeMerchantIdx] ?? matchingMerchants[0];
                        if (target) {
                          handleSelectMerchant(target);
                        }
                      } else if (e.key === 'Escape') {
                        setMerchantDropdownOpen(false);
                      }
                    }}
                  />
                  {merchantSearch && (
                    <button
                      type="button"
                      className="search-clear-btn"
                      aria-label="Очистить поиск"
                      onClick={() => {
                        setMerchantSearch('');
                        setSelectedMerchant(null);
                        setMerchantDropdownOpen(true);
                        setActiveMerchantIdx(0);
                      }}
                    >
                      <X size={13} />
                    </button>
                  )}
                </div>

                {merchantDropdownOpen && (
                  <div
                    id="merchant-search-listbox"
                    className="merchant-dropdown"
                    role="listbox"
                  >
                    {matchingMerchants.length > 0 ? (
                      matchingMerchants.map((merchant, idx) => {
                        const cat = categoryByCode.get(merchant.categoryCode);
                        return (
                          <button
                            key={merchant.id}
                            type="button"
                            role="option"
                            aria-selected={idx === activeMerchantIdx}
                            className={`merchant-option ${
                              idx === activeMerchantIdx ? 'is-active' : ''
                            }`}
                            onMouseEnter={() => setActiveMerchantIdx(idx)}
                            onClick={() => handleSelectMerchant(merchant)}
                          >
                            <span className="merchant-option-main">
                              <span className="merchant-option-icon">
                                <CategoryIcon
                                  icon={cat?.icon ?? 'sparkles'}
                                  size={15}
                                />
                              </span>
                              <span className="merchant-option-name">
                                {merchant.name}
                              </span>
                            </span>
                            <span className="merchant-option-cat">
                              {cat?.name ?? merchant.categoryCode}
                            </span>
                          </button>
                        );
                      })
                    ) : (
                      <div className="merchant-empty">
                        Магазин не найден - выберите категорию ниже
                      </div>
                    )}
                  </div>
                )}
              </div>
            </div>

            {selectedMerchant && (
              <div className="selected-merchant-pill">
                <Store size={13} />
                <span>
                  <strong>{selectedMerchant.name}</strong> →{' '}
                  {categoryByCode.get(selectedMerchant.categoryCode)?.name ??
                    selectedMerchant.categoryCode}
                </span>
                <button
                  type="button"
                  className="search-clear-btn"
                  aria-label="Сбросить магазин"
                  onClick={() => {
                    setSelectedMerchant(null);
                    setMerchantSearch('');
                  }}
                >
                  <X size={12} />
                </button>
              </div>
            )}

            <div className="category-grid">
              {categories.map((cat) => {
                const isSelected = cat.code === selectedCategory;
                return (
                  <button
                    key={cat.id}
                    type="button"
                    className={`category-tile ${isSelected ? 'selected' : ''}`}
                    onClick={() => {
                      setSelectedCategory(cat.code);
                      if (
                        selectedMerchant &&
                        selectedMerchant.categoryCode !== cat.code
                      ) {
                        setSelectedMerchant(null);
                        setMerchantSearch('');
                      }
                    }}
                  >
                    <span className="cat-icon">
                      <CategoryIcon icon={cat.icon} size={18} />
                    </span>
                    <span className="cat-name">{cat.name}</span>
                  </button>
                );
              })}
            </div>
          </div>

          <div className="calc-block">
            <div className="block-label-row">
              <label className="field-label" htmlFor="amount-input">
                2. Сумма покупки
              </label>
            </div>
            <div className="amount-block">
              <div className="amount-input-wrap">
                <input
                  id="amount-input"
                  type="text"
                  inputMode="decimal"
                  className="amount-input"
                  value={amountInput}
                  onChange={(e) => setAmountInput(sanitizeMoneyInput(e.target.value))}
                  onBlur={() => commitAmountNow(normalizedAmount)}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter') {
                      e.currentTarget.blur();
                      commitAmountNow(normalizedAmount);
                    }
                  }}
                  placeholder="Введите сумму"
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
                    onClick={() => {
                      setAmountInput(preset);
                      commitAmountNow(preset);
                    }}
                  >
                    {formatRub(preset)}
                  </button>
                ))}
              </div>
            </div>
          </div>
        </div>
      </section>

      {voiceResult && (
        <div className="voice-result-banner">
          <div className="voice-result-quote">
            <Mic size={15} />
            <span>«{voiceResult.transcript}»</span>
          </div>
          <button
            type="button"
            className="search-clear-btn"
            onClick={() => setVoiceResult(null)}
            aria-label="Скрыть распознанную фразу"
          >
            <X size={15} />
          </button>
        </div>
      )}

      {paidFeedback && (
        <div className="toast-banner">
          <CheckCircle2 size={18} />
          <span>{paidFeedback}</span>
        </div>
      )}

      {recordMutation.isError && (
        <div className="state-box state-error">
          Не удалось записать покупку:{' '}
          {(recordMutation.error as Error).message}
        </div>
      )}

      {/* Экран 2: Результаты расчёта */}
      {isResultsFirst && (
        <section ref={resultsSectionRef} className="results-section">
          <div className="results-header">
            <h2 className="section-title">
              <span
                key={`${positiveResults.length === 0 ? '0' : positiveResults.length === 1 ? '1' : 'many'}-${effectiveScope}`}
                className="heading-fade"
              >
                {formatTopHeading(positiveResults.length, effectiveScope)}
              </span>
              {isFetching && <span className="updating-pill">Обновление...</span>}
            </h2>
            {recommendation && visibleSlides.length > 1 && (
              <div className="carousel-controls">
                <span className="carousel-counter">
                  {activeSlide + 1} / {visibleSlides.length}
                </span>
                <button
                  type="button"
                  className="carousel-nav-btn"
                  onClick={() => scrollToSlide(activeSlide - 1)}
                  disabled={activeSlide <= 0}
                  aria-label="Предыдущая карта"
                >
                  <ChevronLeft size={16} />
                </button>
                <button
                  type="button"
                  className="carousel-nav-btn"
                  onClick={() => scrollToSlide(activeSlide + 1)}
                  disabled={activeSlide >= visibleSlides.length - 1}
                  aria-label="Следующая карта"
                >
                  <ChevronRight size={16} />
                </button>
              </div>
            )}
          </div>

          {error && (
            <div className="state-box state-error">
              Ошибка расчёта: {(error as Error).message}
            </div>
          )}

          {recommendation &&
            recommendation.all_results.length === 0 && (
              <div className="state-box">
                В разделе «Мои карты» пока пусто.{' '}
                <button
                  type="button"
                  className="link-btn"
                  onClick={onGoToMyCards}
                >
                  Добавьте свои карты
                </button>
                , чтобы увидеть расчёт кэшбэка по ним.
              </div>
            )}

          {recommendation &&
            recommendation.all_results.length > 0 && (
              <div className={`results-stage ${isFetching ? 'is-fetching' : ''}`}>
                {visibleSlides.length > 0 ? (
                  <>
                    <div
                      ref={carouselRef}
                      className={`rec-carousel-track ${
                        visibleSlides.length === 1 && !hasMoreTop ? 'is-single' : ''
                      }`}
                      onScroll={handleCarouselScroll}
                    >
                      {visibleSlides.map((slide) =>
                        slide.kind === 'rec'
                          ? renderRecCard(slide.item)
                          : renderOfferCard(slide.offer)
                      )}
                      {hasMoreTop && (
                        <button
                          type="button"
                          className="rec-show-all-tile"
                          onClick={handleShowAllTop}
                          aria-label={`Показать все карты (${topSlides.length})`}
                        >
                          <span className="rec-show-all-arrow">
                            <ArrowRight size={18} />
                          </span>
                          <span className="rec-show-all-label">Показать все</span>
                        </button>
                      )}
                    </div>

                    {visibleSlides.length > 1 && (
                      <div className="carousel-footer">
                        <div className="carousel-dots" role="tablist" aria-label="Карты топа">
                          {visibleSlides.map((slide, idx) => (
                            <button
                              key={
                                slide.kind === 'rec'
                                  ? slide.item.card_id
                                  : `offer-${slide.offer.card_id}`
                              }
                              type="button"
                              role="tab"
                              aria-selected={idx === activeSlide}
                              aria-label={
                                slide.kind === 'rec'
                                  ? `${idx + 1} место: ${slide.item.card_name}`
                                  : `Рекомендация: ${slide.offer.card_name}`
                              }
                              className={`carousel-dot ${idx === activeSlide ? 'active' : ''}`}
                              onClick={() => scrollToSlide(idx)}
                            />
                          ))}
                        </div>
                      </div>
                    )}
                  </>
                ) : (
                  <div className="state-box">
                    По этой категории и сумме карты с положительным кэшбэком (+) не найдены.
                  </div>
                )}

                {zeroResults.length > 0 && (
                  <div className="zero-cards-wrap">
                    <button
                      type="button"
                      className={`show-all-btn ${showZeroCards ? 'expanded' : ''}`}
                      onClick={() => setShowZeroCards((v) => !v)}
                      aria-expanded={showZeroCards}
                    >
                      <span>
                        {showZeroCards
                          ? 'Скрыть карты без кэшбэка'
                          : `Карты с 0 ₽ (${zeroResults.length})`}
                      </span>
                      <ChevronDown size={16} className="show-all-chevron" />
                    </button>

                    {showZeroCards && (
                      <div className="top3-grid extra-grid">
                        {zeroResults.map(renderRecCard)}
                      </div>
                    )}
                  </div>
                )}
              </div>
            )}
        </section>
      )}
    </div>
  );
}
