import { mockApi } from './mockServer';
import type {
  Account,
  CardDetail,
  CardSummary,
  Category,
  MonthlyStatsResponse,
  RecommendationRequest,
  RecommendationResponse,
  UserCard,
  VoiceParseResponse,
  VoiceStatusResponse,
} from '../types/api';

const USE_HTTP_API = import.meta.env.VITE_API_MODE !== 'mock';

async function httpRequest<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`/api/v1${path}`, {
    ...init,
    credentials: 'include',
    headers: {
      'Content-Type': 'application/json',
      ...(init?.headers ?? {}),
    },
  });
  if (!res.ok) {
    const requestId = res.headers.get('X-Request-ID');
    const text = await res.text();
    let detail = text || res.statusText;
    try {
      const parsed = JSON.parse(text) as { detail?: string };
      if (parsed?.detail) detail = parsed.detail;
    } catch {
      // keep raw text
    }
    console.error('[CashBacker API error]', {
      path,
      status: res.status,
      requestId,
      detail,
    });
    throw new Error(`API ${res.status}: ${detail}`);
  }
  if (res.status === 204) {
    return undefined as T;
  }
  return (await res.json()) as T;
}

export const apiClient = {
  isMockMode: !USE_HTTP_API,

  getCategories(): Promise<Category[]> {
    return USE_HTTP_API ? httpRequest('/categories') : mockApi.getCategories();
  },

  getRecommendations(
    payload: RecommendationRequest
  ): Promise<RecommendationResponse> {
    return USE_HTTP_API
      ? httpRequest('/recommendations', {
          method: 'POST',
          body: JSON.stringify(payload),
        })
      : mockApi.getRecommendations(payload);
  },

  getCards(params?: {
    category_code?: string;
    bank_slug?: string;
    search?: string;
  }): Promise<CardSummary[]> {
    if (!USE_HTTP_API) return mockApi.getCards(params);
    const qs = new URLSearchParams();
    if (params?.category_code) qs.set('category_code', params.category_code);
    if (params?.bank_slug) qs.set('bank_slug', params.bank_slug);
    if (params?.search) qs.set('search', params.search);
    const suffix = qs.toString() ? `?${qs.toString()}` : '';
    return httpRequest(`/cards${suffix}`);
  },

  getCardDetail(cardId: string): Promise<CardDetail> {
    return USE_HTTP_API
      ? httpRequest(`/cards/${encodeURIComponent(cardId)}`)
      : mockApi.getCardDetail(cardId);
  },

  getMyCards(): Promise<UserCard[]> {
    return USE_HTTP_API ? httpRequest('/my-cards') : mockApi.getMyCards();
  },

  addMyCard(cardId: string): Promise<UserCard[]> {
    return USE_HTTP_API
      ? httpRequest('/my-cards', {
          method: 'POST',
          body: JSON.stringify({ card_id: cardId }),
        })
      : mockApi.addMyCard(cardId);
  },

  removeMyCard(id: string): Promise<UserCard[]> {
    return USE_HTTP_API
      ? httpRequest(`/my-cards/${encodeURIComponent(id)}`, {
          method: 'DELETE',
        })
      : mockApi.removeMyCard(id);
  },

  updateMyCardCategories(
    userCardId: string,
    selectedCategoryCodes: string[]
  ): Promise<UserCard[]> {
    return USE_HTTP_API
      ? httpRequest(`/my-cards/${encodeURIComponent(userCardId)}`, {
          method: 'PATCH',
          body: JSON.stringify({
            selected_category_codes: selectedCategoryCodes,
          }),
        })
      : mockApi.updateMyCardCategories(userCardId, selectedCategoryCodes);
  },

  updateMyCardLimit(
    userCardId: string,
    usedCashbackRub: string
  ): Promise<UserCard[]> {
    return USE_HTTP_API
      ? httpRequest(`/my-cards/${encodeURIComponent(userCardId)}/limit`, {
          method: 'PATCH',
          body: JSON.stringify({ used_cashback_rub: usedCashbackRub }),
        })
      : mockApi.updateMyCardLimit(userCardId, usedCashbackRub);
  },

  getStats(): Promise<MonthlyStatsResponse> {
    return USE_HTTP_API ? httpRequest('/stats') : mockApi.getStats();
  },

  recordPurchase(input: {
    card_id: string;
    category_code: string;
    amount_rub: string;
    cashback_rub: string;
  }): Promise<MonthlyStatsResponse> {
    return USE_HTTP_API
      ? httpRequest('/stats', {
          method: 'POST',
          body: JSON.stringify(input),
        })
      : mockApi.recordPurchase(input);
  },

  async getMe(): Promise<Account | null> {
    if (!USE_HTTP_API) return mockApi.getMe();
    const res = await fetch('/api/v1/auth/me', {
      credentials: 'include',
    });
    if (res.status === 401) {
      return null;
    }
    if (!res.ok) {
      const text = await res.text();
      throw new Error(`API ${res.status}: ${text || res.statusText}`);
    }
    return (await res.json()) as Account;
  },

  async register(email: string, password: string): Promise<Account> {
    if (!USE_HTTP_API) return mockApi.register(email, password);
    return httpRequest<Account>('/auth/register', {
      method: 'POST',
      body: JSON.stringify({ email, password }),
    });
  },

  async login(email: string, password: string): Promise<Account> {
    if (!USE_HTTP_API) return mockApi.login(email, password);
    return httpRequest<Account>('/auth/login', {
      method: 'POST',
      body: JSON.stringify({ email, password }),
    });
  },

  async logout(): Promise<void> {
    if (!USE_HTTP_API) return mockApi.logout();
    await httpRequest<void>('/auth/logout', { method: 'POST' });
  },

  async deleteAccount(password: string): Promise<void> {
    if (!USE_HTTP_API) return mockApi.deleteAccount(password);
    await httpRequest<void>('/auth/me', {
      method: 'DELETE',
      body: JSON.stringify({ password }),
    });
  },

  async getVoiceStatus(): Promise<VoiceStatusResponse> {
    if (!USE_HTTP_API) {
      return {
        stt_available: false,
        stt_model: 'local',
        llm_enabled: false,
        llm_model: 'rules',
      };
    }
    return httpRequest<VoiceStatusResponse>('/voice/status');
  },

  async parseVoiceAudio(audioBlob: Blob): Promise<VoiceParseResponse> {
    if (!USE_HTTP_API) {
      throw new Error('Распознавание аудио доступно только при запущенном backend API');
    }
    const form = new FormData();
    form.append('audio', audioBlob, 'voice.wav');
    const res = await fetch('/api/v1/voice/parse', {
      method: 'POST',
      credentials: 'include',
      body: form,
    });
    if (!res.ok) {
      const text = await res.text();
      let detail = text || res.statusText;
      try {
        const parsed = JSON.parse(text) as { detail?: string };
        if (parsed?.detail) detail = parsed.detail;
      } catch {
        // keep raw text
      }
      throw new Error(detail);
    }
    return (await res.json()) as VoiceParseResponse;
  },

  async parseVoiceText(text: string): Promise<VoiceParseResponse> {
    return httpRequest<VoiceParseResponse>('/voice/parse-text', {
      method: 'POST',
      body: JSON.stringify({ text }),
    });
  },
};
