import type {
  CompareItem,
  LanguageCount,
  Repository,
  SearchHistorySummary,
  SearchStatusResponse,
  TrendingResponse,
} from '../types/api';

async function fetchJson<T>(url: string, options?: RequestInit): Promise<T> {
  const res = await fetch(url, {
    headers: { 'Content-Type': 'application/json', ...(options?.headers || {}) },
    ...options,
  });
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(body.detail || `Request failed with status ${res.status}`);
  }
  return res.json();
}

export const api = {
  health: () => fetchJson<{ status: string; app: string; github_token_configured: boolean }>('/api/health'),
  rateLimit: () => fetchJson<{ core: any; search: any; authenticated: boolean }>('/api/rate-limit'),
  createSearch: (payload: {
    query: string;
    language?: string | null;
    min_stars?: number | null;
    include_archived?: boolean;
    ranking_mode?: string;
  }) => fetchJson<{ search_id: string; status: string }>('/api/search', {
    method: 'POST',
    body: JSON.stringify(payload),
  }),
  getSearch: (
    searchId: string,
    params?: { sort?: string; language?: string; min_stars?: number; include_archived?: boolean; page?: number; per_page?: number }
  ) => {
    const qs = new URLSearchParams();
    if (params?.sort) qs.set('sort', params.sort);
    if (params?.language) qs.set('language', params.language);
    if (params?.min_stars !== undefined) qs.set('min_stars', String(params.min_stars));
    if (params?.include_archived !== undefined) qs.set('include_archived', String(params.include_archived));
    if (params?.page) qs.set('page', String(params.page));
    if (params?.per_page) qs.set('per_page', String(params.per_page));
    return fetchJson<SearchStatusResponse>(`/api/search/${searchId}?${qs.toString()}`);
  },
  cancelSearch: (searchId: string) =>
    fetchJson<{ search_id: string; cancellation_requested: boolean }>(`/api/search/${searchId}/cancel`, {
      method: 'POST',
    }),
  getSearchHistory: (limit = 10) => fetchJson<SearchHistorySummary[]>(`/api/search/history?limit=${limit}`),
  getRepository: (owner: string, repo: string, refresh = false) =>
    fetchJson<{ repository: Repository; health_indicators: string[] }>(
      `/api/repositories/${owner}/${repo}?refresh=${refresh}`
    ),
  getTrending: (period: string, language?: string) => {
    const qs = new URLSearchParams({ period });
    if (language) qs.set('language', language);
    return fetchJson<TrendingResponse>(`/api/trending?${qs.toString()}`);
  },
  compare: (repos: string[]) =>
    fetchJson<{ items: CompareItem[] }>(`/api/compare?repos=${encodeURIComponent(repos.join(','))}`),
  getLanguages: () => fetchJson<LanguageCount[]>('/api/languages'),
};

