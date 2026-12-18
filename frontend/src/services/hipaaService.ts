import { API_ENDPOINTS } from '../constants/apiEndpoints';
import type { ControlCheckItem, HipaaCategorySummary } from '../types/compliance';
import { apiConfig, apiRequest } from './apiClient';
import {
  ILLUSTRATIVE_HIPAA_CATEGORIES,
  ILLUSTRATIVE_HIPAA_CONTROLS,
} from './mockData/hipaa.mock';

export interface HipaaAssessmentPayload {
  categories: HipaaCategorySummary[];
  controls: ControlCheckItem[];
}

export const hipaaService = {
  async getAssessment(): Promise<HipaaAssessmentPayload> {
    if (apiConfig.useMockData) {
      return {
        categories: [...ILLUSTRATIVE_HIPAA_CATEGORIES],
        controls: [...ILLUSTRATIVE_HIPAA_CONTROLS],
      };
    }
    return apiRequest<HipaaAssessmentPayload>(API_ENDPOINTS.HIPAA_ASSESSMENT);
  },
};
