import { API_ENDPOINTS } from '../constants/apiEndpoints';
import type { Finding, FindingLifecycleStatus } from '../types/compliance';
import { apiConfig, apiRequest } from './apiClient';
import { ILLUSTRATIVE_FINDINGS } from './mockData/findings.mock';

export const findingsService = {
  async listFindings(): Promise<Finding[]> {
    if (apiConfig.useMockData) {
      return [...ILLUSTRATIVE_FINDINGS];
    }
    return apiRequest<Finding[]>(API_ENDPOINTS.FINDINGS);
  },

  async updateFindingStatus(
    findingId: string,
    lifecycleStatus: FindingLifecycleStatus,
  ): Promise<{ id: string; lifecycleStatus: FindingLifecycleStatus }> {
    if (apiConfig.useMockData) {
      return { id: findingId, lifecycleStatus };
    }
    return apiRequest(API_ENDPOINTS.FINDING_DETAIL(findingId), {
      method: 'PATCH',
      body: JSON.stringify({ lifecycleStatus }),
    });
  },
};
