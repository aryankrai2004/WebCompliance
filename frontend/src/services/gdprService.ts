import { API_ENDPOINTS } from '../constants/apiEndpoints';
import type {
  ConsentTestSummary,
  GdprCategoryMetric,
  GdprTrackerIndicator,
} from '../types/compliance';
import { apiConfig, apiRequest } from './apiClient';
import {
  ILLUSTRATIVE_GDPR_CATEGORIES,
  ILLUSTRATIVE_GDPR_TRACKERS,
} from './mockData/gdpr.mock';

export interface GdprAssessmentPayload {
  categories: GdprCategoryMetric[];
  trackers: GdprTrackerIndicator[];
  consentTest?: ConsentTestSummary | null;
  scopeDisclaimer?: string;
}

export const gdprService = {
  async getAssessment(): Promise<GdprAssessmentPayload> {
    if (apiConfig.useMockData) {
      return {
        categories: [...ILLUSTRATIVE_GDPR_CATEGORIES],
        trackers: [...ILLUSTRATIVE_GDPR_TRACKERS],
        consentTest: null,
      };
    }
    return apiRequest<GdprAssessmentPayload>(API_ENDPOINTS.GDPR_ASSESSMENT);
  },
};
