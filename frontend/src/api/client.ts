import {
  getOrCreateSessionToken,
  mockApi,
  rotateSessionToken,
  setSessionToken,
} from './mockServer';
import type {
  Account,
  CardDetail,
  CardSummary,
  Category,
  MonthlyStatsResponse,
  RecommendationRequest,
  RecommendationResponse,
  UserCard,
} from '../types/api';

const USE_HTTP_API = import.meta.env.VITE_API_MODE !== 'mock';

let sessionBootstrapPromise: Promise<void> | null = null;

async function rawHttpRequest<T>(path: string, init?: RequestInit): Promise<T> {
  const token = getOrCreateSessionToken();
  const res = await fetch(`/api/v1${path}`, {
    ...init,
    credentials: 'include',
    headers: {
      'Content-Type': 'application/json',
      'x-session-token': token,
      ...(init?.headers ?? {}),
    },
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
    throw new Error(`API ${res.status}: ${detail}`);
  }
  if (res.status === 204) {
    return undefined as T;
  }
  return (await res.json()) as T;
}

function ensureSessionReady(): Promise<void> {
  if (!USE_HTTP_API) return Promise.resolve();
  if (!sessionBootstrapPromise) {
    sessionBootstrapPromise = rawHttpRequest<UserCard[]>('/my-cards')
      .then(() => undefined)
      .catch(() => undefined);
  }
  return sessionBootstrapPromise;
}

async function httpRequest<T>(path: string, init?: RequestInit): Promise<T> {
  await ensureSessionReady();
  return rawHttpRequest<T>(path, init);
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
    if (!USE_HTTP_API) return mockApi.getMyCards();
    const req = rawHttpRequest<UserCard[]>('/my-cards');
    if (!sessionBootstrapPromise) {
      sessionBootstrapPromise = req.then(() => undefined, () => undefined);
    }
    return req;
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
    await ensureSessionReady();
    const token = getOrCreateSessionToken();
    const res = await fetch('/api/v1/auth/me', {
      credentials: 'include',
      headers: {
        'Content-Type': 'application/json',
        'x-session-token': token,
      },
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
    const acc = await httpRequest<Account>('/auth/register', {
      method: 'POST',
      body: JSON.stringify({ email, password }),
    });
    if (acc.session_token) {
      setSessionToken(acc.session_token);
      sessionBootstrapPromise = Promise.resolve();
    }
    return acc;
  },

  async login(email: string, password: string): Promise<Account> {
    if (!USE_HTTP_API) return mockApi.login(email, password);
    const acc = await rawHttpRequest<Account>('/auth/login', {
      method: 'POST',
      body: JSON.stringify({ email, password }),
    });
    if (acc.session_token) {
      setSessionToken(acc.session_token);
      sessionBootstrapPromise = Promise.resolve();
    }
    return acc;
  },

  async logout(): Promise<void> {
    if (!USE_HTTP_API) return mockApi.logout();
    await rawHttpRequest<void>('/auth/logout', { method: 'POST' });
    rotateSessionToken();
    sessionBootstrapPromise = null;
  },

  async deleteAccount(): Promise<void> {
    if (!USE_HTTP_API) return mockApi.deleteAccount();
    await rawHttpRequest<void>('/auth/me', { method: 'DELETE' });
    rotateSessionToken();
    sessionBootstrapPromise = null;
  },
};
