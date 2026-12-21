import { API_ENDPOINTS } from '../constants/apiEndpoints';
import type {
  SearchHistoryCategory,
  SearchHistoryItem,
  SearchHistoryListResponse,
} from '../types/compliance';
import { apiConfig, apiRequest } from './apiClient';

export const searchHistoryService = {
  async recordSearch(input: {
    query: string;
    category: SearchHistoryCategory;
    projectId?: string | null;
    scanId?: string | null;
  }): Promise<SearchHistoryItem | null> {
    if (apiConfig.useMockData) return null;
    const cleaned = input.query.trim();
    if (cleaned.length < 2) return null;
    return apiRequest<SearchHistoryItem>(API_ENDPOINTS.SEARCH_HISTORY, {
      method: 'POST',
      body: JSON.stringify({
        query: cleaned,
        category: input.category,
        project_id: input.projectId || null,
        scan_id: input.scanId || null,
      }),
    });
  },

  async listHistory(params?: {
    q?: string;
    category?: string;
    dateFrom?: string;
    dateTo?: string;
    sort?: 'newest' | 'oldest';
    page?: number;
    pageSize?: number;
  }): Promise<SearchHistoryListResponse> {
    if (apiConfig.useMockData) {
      return { items: [], total: 0, page: 1, page_size: 20, total_pages: 1, retention_days: null };
    }
    const q = new URLSearchParams();
    if (params?.q) q.set('q', params.q);
    if (params?.category && params.category !== 'ALL') q.set('category', params.category);
    if (params?.dateFrom) q.set('date_from', params.dateFrom);
    if (params?.dateTo) q.set('date_to', params.dateTo);
    if (params?.sort) q.set('sort', params.sort);
    if (params?.page) q.set('page', String(params.page));
    if (params?.pageSize) q.set('page_size', String(params.pageSize));
    const qs = q.toString();
    return apiRequest<SearchHistoryListResponse>(
      qs ? `${API_ENDPOINTS.SEARCH_HISTORY}?${qs}` : API_ENDPOINTS.SEARCH_HISTORY,
    );
  },

  async deleteEntry(historyId: string): Promise<{ deleted_count: number; message: string }> {
    return apiRequest<{ deleted_count: number; message: string }>(
      API_ENDPOINTS.SEARCH_HISTORY_DETAIL(historyId),
      { method: 'DELETE' },
    );
  },

  async clearHistory(params?: {
    lastDays?: number;
    dateFrom?: string;
    dateTo?: string;
  }): Promise<{ deleted_count: number; message: string }> {
    const q = new URLSearchParams();
    if (params?.lastDays) q.set('last_days', String(params.lastDays));
    if (params?.dateFrom) q.set('date_from', params.dateFrom);
    if (params?.dateTo) q.set('date_to', params.dateTo);
    const qs = q.toString();
    return apiRequest<{ deleted_count: number; message: string }>(
      qs ? `${API_ENDPOINTS.SEARCH_HISTORY}?${qs}` : API_ENDPOINTS.SEARCH_HISTORY,
      { method: 'DELETE' },
    );
  },

  async deleteOlderThan(days: number): Promise<{ deleted_count: number; message: string }> {
    return apiRequest<{ deleted_count: number; message: string }>(
      API_ENDPOINTS.SEARCH_HISTORY_OLDER_THAN(days),
      { method: 'DELETE' },
    );
  },
};
