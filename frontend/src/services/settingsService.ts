import { API_ENDPOINTS } from '../constants/apiEndpoints';
import type { AppSettings, SystemHealth } from '../types/compliance';
import { apiConfig, apiRequest } from './apiClient';
import { DEFAULT_APP_SETTINGS, INITIAL_SYSTEM_HEALTH } from './mockData/settings.mock';

export const settingsService = {
  async getSettings(): Promise<AppSettings> {
    if (apiConfig.useMockData) {
      return structuredClone(DEFAULT_APP_SETTINGS);
    }
    return apiRequest<AppSettings>(API_ENDPOINTS.SETTINGS);
  },

  async saveSettings(next: AppSettings): Promise<AppSettings> {
    if (apiConfig.useMockData) {
      return structuredClone(next);
    }
    return apiRequest<AppSettings>(API_ENDPOINTS.SETTINGS, {
      method: 'PUT',
      body: JSON.stringify(next),
    });
  },

  async getSystemHealth(): Promise<SystemHealth> {
    if (apiConfig.useMockData) {
      return { ...INITIAL_SYSTEM_HEALTH };
    }
    return apiRequest<SystemHealth>(API_ENDPOINTS.HEALTH);
  },
};
