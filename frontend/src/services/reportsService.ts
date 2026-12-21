import { API_ENDPOINTS } from '../constants/apiEndpoints';
import type { Framework, ReportRecord } from '../types/compliance';
import { apiConfig, apiDownloadFile, apiRequest } from './apiClient';
import { ILLUSTRATIVE_REPORTS } from './mockData/reports.mock';

export const reportsService = {
  async listReports(): Promise<ReportRecord[]> {
    if (apiConfig.useMockData) {
      return [...ILLUSTRATIVE_REPORTS];
    }
    return apiRequest<ReportRecord[]>(API_ENDPOINTS.REPORTS);
  },

  async generateReport(input: {
    scanId: string;
    framework: Framework;
    title?: string;
  }): Promise<ReportRecord> {
    return apiRequest<ReportRecord>(API_ENDPOINTS.REPORTS, {
      method: 'POST',
      body: JSON.stringify(input),
    });
  },

  async deleteReport(reportId: string): Promise<void> {
    await apiRequest<void>(API_ENDPOINTS.REPORT_DETAIL(reportId), {
      method: 'DELETE',
    });
  },

  async deleteAllReports(): Promise<{ deleted: number }> {
    return apiRequest<{ deleted: number }>(API_ENDPOINTS.REPORTS, {
      method: 'DELETE',
    });
  },

  async downloadReportFile(reportId: string, format: 'pdf' | 'xlsx' | 'json' | 'csv'): Promise<void> {
    await apiDownloadFile(
      API_ENDPOINTS.REPORT_EXPORT(reportId, format),
      `compliance-report-${reportId}.${format}`,
    );
  },

  getDownloadUrl(reportId: string, format: 'pdf' | 'xlsx' | 'json' | 'csv'): string {
    return `${apiConfig.baseUrl}/api/v1/reports/${encodeURIComponent(reportId)}/download?format=${format}`;
  },
};
