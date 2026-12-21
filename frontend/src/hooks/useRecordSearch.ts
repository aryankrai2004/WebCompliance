import { useEffect, useRef } from 'react';
import { useAppState } from '../context/AppStateContext';
import { apiConfig } from '../services/apiClient';
import { searchHistoryService } from '../services/searchHistoryService';
import type { SearchHistoryCategory } from '../types/compliance';

export function useRecordSearch(
  debouncedQuery: string,
  category: SearchHistoryCategory,
  meta?: { projectId?: string | null; scanId?: string | null },
): void {
  const { authStatus } = useAppState();
  const lastRecordedRef = useRef<string>('');

  useEffect(() => {
    const cleaned = debouncedQuery.trim();
    if (
      apiConfig.useMockData ||
      authStatus !== 'authenticated' ||
      cleaned.length < 2 ||
      cleaned === lastRecordedRef.current
    ) {
      return;
    }
    lastRecordedRef.current = cleaned;
    void searchHistoryService
      .recordSearch({
        query: cleaned,
        category,
        projectId: meta?.projectId,
        scanId: meta?.scanId,
      })
      .catch(() => {
        // Non-blocking background search capture
      });
  }, [debouncedQuery, category, authStatus, meta?.projectId, meta?.scanId]);
}
