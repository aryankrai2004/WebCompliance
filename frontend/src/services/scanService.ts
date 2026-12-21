import { API_ENDPOINTS } from '../constants/apiEndpoints';
import type {
  ActivityFeedItem,
  DashboardMetrics,
  FrameworkSummary,
  ScanComparisonResult,
  ScanConfiguration,
  ScanExecutionState,
  ScanRecord,
  SecurityAlert,
} from '../types/compliance';
import { validateTargetUrl } from '../utils/formatters';
import { apiConfig, apiRequest } from './apiClient';
import {
  DEFAULT_SCAN_CONFIGURATION,
  ILLUSTRATIVE_ACTIVITY_FEED,
  ILLUSTRATIVE_GDPR_SUMMARY,
  ILLUSTRATIVE_HIPAA_SUMMARY,
  ILLUSTRATIVE_SCANS,
  ILLUSTRATIVE_SCAN_ACTIVITY_7D,
} from './mockData/scans.mock';

export interface UrlValidationResult {
  valid: boolean;
  domain: string;
  reachable: boolean;
  httpsEnabled: boolean;
  tlsSummary: string;
  message: string;
}

export interface DashboardSummaryResponse extends Partial<DashboardMetrics> {
  hipaa: FrameworkSummary;
  gdpr: FrameworkSummary;
  activity7d: Array<{ day: string; label: string; scans: number }>;
  recentActivity: ActivityFeedItem[];
  recentAlerts?: SecurityAlert[];
}

export const scanService = {
  async listScans(): Promise<ScanRecord[]> {
    if (apiConfig.useMockData) {
      return [...ILLUSTRATIVE_SCANS];
    }
    return apiRequest<ScanRecord[]>(API_ENDPOINTS.SCANS);
  },

  async getFrameworkSummaries(params?: {
    days?: number;
    projectId?: string;
  }): Promise<DashboardSummaryResponse> {
    if (apiConfig.useMockData) {
      return {
        totalProjects: 0,
        totalScans: ILLUSTRATIVE_SCANS.length,
        completedScans: ILLUSTRATIVE_SCANS.length,
        runningScans: 0,
        failedScans: 0,
        totalFindings: 0,
        criticalFindings: 0,
        highFindings: 0,
        mediumFindings: 0,
        lowFindings: 0,
        openFindings: 0,
        resolvedFindings: 0,
        unreadAlerts: 0,
        openAlerts: 0,
        unreadNotifications: 0,
        totalHipaaChecksEvaluated: ILLUSTRATIVE_HIPAA_SUMMARY.totalControls,
        totalGdprChecksEvaluated: ILLUSTRATIVE_GDPR_SUMMARY.totalControls,
        manualReviewCount:
          ILLUSTRATIVE_HIPAA_SUMMARY.manualReview + ILLUSTRATIVE_GDPR_SUMMARY.manualReview,
        findingsByFramework: { HIPAA: 0, GDPR: 0 },
        scanStatusDistribution: { completed: ILLUSTRATIVE_SCANS.length, running: 0, failed: 0, cancelled: 0 },
        projectActivity: [],
        recentAlerts: [],
        hipaa: { ...ILLUSTRATIVE_HIPAA_SUMMARY },
        gdpr: { ...ILLUSTRATIVE_GDPR_SUMMARY },
        activity7d: [...ILLUSTRATIVE_SCAN_ACTIVITY_7D],
        recentActivity: [...ILLUSTRATIVE_ACTIVITY_FEED],
      };
    }
    return apiRequest<DashboardSummaryResponse>(API_ENDPOINTS.DASHBOARD_SUMMARY_QUERY(params));
  },

  async createScan(config: ScanConfiguration): Promise<ScanExecutionState> {
    return apiRequest<ScanExecutionState>(API_ENDPOINTS.SCANS, {
      method: 'POST',
      body: JSON.stringify({
        projectId: config.projectId || undefined,
        applicabilityId: config.applicabilityId || undefined,
        targetUrl: config.targetUrl,
        authorizationConfirmed: config.authorizationConfirmed,
        authorizedTargetDomains: config.authorizedTargetDomains,
        approvedThirdPartyDomains: config.approvedThirdPartyDomains,
        maxPages: config.maxPages,
        maxDepth: config.maxDepth,
        requestTimeoutMs: config.requestTimeoutMs,
        frameworkMode: config.frameworkMode,
        openapiSpecRaw: config.openapiSpecRaw || undefined,
        modules: config.modules,
        privacySafeguards: config.privacySafeguards,
        syntheticAccount:
          config.modules.syntheticAuthTesting && config.syntheticAccount?.loginUrl
            ? config.syntheticAccount
            : undefined,
      }),
    });
  },

  async getScanProgress(scanId: string): Promise<ScanExecutionState> {
    return apiRequest<ScanExecutionState>(API_ENDPOINTS.SCAN_PROGRESS(scanId));
  },

  async pauseScan(scanId: string): Promise<ScanExecutionState> {
    return apiRequest<ScanExecutionState>(API_ENDPOINTS.SCAN_PAUSE(scanId), {
      method: 'POST',
    });
  },

  async resumeScan(scanId: string): Promise<ScanExecutionState> {
    return apiRequest<ScanExecutionState>(API_ENDPOINTS.SCAN_RESUME(scanId), {
      method: 'POST',
    });
  },

  async cancelScan(scanId: string): Promise<ScanExecutionState> {
    return apiRequest<ScanExecutionState>(API_ENDPOINTS.SCAN_CANCEL(scanId), {
      method: 'POST',
    });
  },

  async retestScan(scanId: string): Promise<ScanExecutionState> {
    return apiRequest<ScanExecutionState>(API_ENDPOINTS.SCAN_RETEST(scanId), {
      method: 'POST',
    });
  },

  async compareScans(baselineId: string, currentId: string): Promise<ScanComparisonResult> {
    return apiRequest<ScanComparisonResult>(
      API_ENDPOINTS.SCAN_COMPARE(baselineId, currentId),
    );
  },

  async deleteScan(scanId: string): Promise<void> {
    await apiRequest<void>(API_ENDPOINTS.SCAN_DETAIL(scanId), {
      method: 'DELETE',
    });
  },

  async deleteAllScans(): Promise<{ deleted: number }> {
    return apiRequest<{ deleted: number }>(API_ENDPOINTS.SCANS, {
      method: 'DELETE',
    });
  },

  getDefaultConfiguration(): ScanConfiguration {
    return structuredClone(DEFAULT_SCAN_CONFIGURATION);
  },

  async validateTargetWebsite(url: string): Promise<UrlValidationResult> {
    if (!apiConfig.useMockData) {
      return apiRequest<UrlValidationResult>(API_ENDPOINTS.SCAN_VALIDATE_URL, {
        method: 'POST',
        body: JSON.stringify({ url }),
      });
    }

    const parsed = validateTargetUrl(url);
    if (!parsed.valid) {
      return {
        valid: false,
        domain: '',
        reachable: false,
        httpsEnabled: false,
        tlsSummary: 'Not checked',
        message: parsed.errorMessage ?? 'Invalid URL.',
      };
    }

    return {
      valid: true,
      domain: parsed.hostname,
      reachable: true,
      httpsEnabled: parsed.isHttps,
      tlsSummary: parsed.isHttps
        ? 'HTTPS / Client Syntax Verified (Live probe requires backend)'
        : 'HTTP Unencrypted (HTTPS strongly recommended)',
      message: parsed.isHttps
        ? 'URL syntax validated locally. Live HTTP reachability will execute on scan start.'
        : 'Warning: URL uses unencrypted HTTP instead of HTTPS.',
    };
  },
};
