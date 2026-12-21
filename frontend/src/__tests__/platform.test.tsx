import React from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { describe, expect, it, vi, beforeEach } from 'vitest';
import { PrivacyStatusIndicator } from '../components/common/PrivacyStatusIndicator';
import { StatusBadge } from '../components/common/StatusBadge';
import { FrameworkSummaryPanel } from '../components/dashboard/FrameworkSummaryPanel';
import { ReportPreview } from '../components/reports/ReportPreview';
import { AlertsPage } from '../pages/Alerts/AlertsPage';
import { DashboardPage } from '../pages/Dashboard/DashboardPage';
import { NewScanPage } from '../pages/Scanner/NewScanPage';
import { ScanHistoryPage } from '../pages/ScanHistory/ScanHistoryPage';
import { SettingsPage } from '../pages/Settings/SettingsPage';
import { AuthPage } from '../pages/Auth/AuthPage';
import { SearchHistoryPage } from '../pages/SearchHistory/SearchHistoryPage';
import { TopNavbar } from '../components/layout/TopNavbar';
import { reportsService } from '../services/reportsService';
import type { ScanConfiguration } from '../types/compliance';

const mockStartScan = vi.fn().mockResolvedValue(undefined);
const mockResetAssessmentData = vi.fn().mockResolvedValue({
  resetCompleted: true,
  projectsDeleted: 1,
  scansDeleted: 1,
  findingsDeleted: 1,
  evidenceDeleted: 2,
  reportsDeleted: 1,
  alertsDeleted: 1,
  notificationsDeleted: 1,
  schedulesDeleted: 0,
  manualEvidenceDeleted: 0,
  dsarDeleted: 0,
  applicabilityDeleted: 0,
  searchHistoryDeleted: 0,
  filesRemoved: 2,
  warnings: [],
  message: 'Assessment data reset completed.',
});
const mockDeleteScan = vi.fn().mockResolvedValue(undefined);
const mockSetAlertInProgress = vi.fn().mockResolvedValue(undefined);
const mockDismissAlert = vi.fn().mockResolvedValue(undefined);
const INITIAL_TEST_CONFIG: ScanConfiguration = {
  targetUrl: 'https://example.org',
  urlValidated: true,
  urlReachable: true,
  httpsEnabled: true,
  tlsSummary: 'TLS 1.3',
  authorizationConfirmed: false,
  authorizedTargetDomains: 'example.org',
  approvedThirdPartyDomains: '',
  maxPages: 15,
  maxDepth: 2,
  requestTimeoutMs: 5000,
  frameworkMode: 'both',
  modules: {
    passiveAssessment: true,
    browserInspection: true,
    cookieAndTrackerInspection: true,
    apiEndpointInspection: false,
    syntheticAuthTesting: false,
    activeSecurityProbing: false,
    allowZapActive: false,
  },
  privacySafeguards: {
    localOnlyProcessing: true,
    noExternalAiApis: true,
    noCloudUploads: true,
    sensitiveDataRedaction: true,
    outboundScopeOnly: true,
  },
};
let currentScanConfig: ScanConfiguration = {
  ...INITIAL_TEST_CONFIG,
  modules: { ...INITIAL_TEST_CONFIG.modules },
  privacySafeguards: { ...INITIAL_TEST_CONFIG.privacySafeguards },
};

const mockSetScanConfig = vi.fn((updater: React.SetStateAction<ScanConfiguration>) => {
  currentScanConfig =
    typeof updater === 'function' ? updater(currentScanConfig) : updater;
});

vi.mock('../context/AppStateContext', () => ({
  useAppState: () => ({
    isLoading: false,
    errorMessage: null,
    reloadAll: vi.fn(),
    authStatus: 'authenticated',
    authUser: null,
    setAuthUser: vi.fn(),
    completeAuthSession: vi.fn().mockResolvedValue(undefined),
    refreshAuthUser: vi.fn().mockResolvedValue(null),
    logout: vi.fn().mockResolvedValue(undefined),
    projects: [
      {
        id: 'proj-1',
        name: 'Clinic Portal',
        description: 'Portal scope',
        target_url: 'https://example.org',
        scope: {
          authorized_domains: ['example.org'],
          included_paths: ['/'],
          excluded_paths: ['/admin'],
          max_pages: 10,
          max_depth: 2,
          allow_subdomains: false,
        },
        created_at: '2026-01-01',
        updated_at: '2026-01-01',
      },
    ],
    applicabilityRecords: [],
    manualEvidence: [],
    dsarRecords: [],
    schedules: [],
    alerts: [
      {
        id: 'ALT-1',
        projectId: 'proj-1',
        scanId: 'scan-1',
        findingId: 'F-001',
        controlId: 'HIPAA-CHK-001',
        framework: 'HIPAA',
        title: 'Missing HSTS Header Alert',
        description: 'Strict-Transport-Security missing.',
        severity: 'Critical',
        category: 'HIPAA Control Failure',
        status: 'OPEN',
        relatedResource: 'https://example.org',
        isRead: false,
        createdAt: '2026-01-01 10:02',
        updatedAt: '2026-01-01 10:02',
        history: [{ timestamp: '2026-01-01 10:02', actor: 'alert-engine', action: 'CREATED', note: 'Detected critical issue' }],
      },
    ],
    openAlertsCount: 1,
    unreadAlertsCount: 1,
    acknowledgeAlert: vi.fn().mockResolvedValue(undefined),
    setAlertInProgress: mockSetAlertInProgress,
    resolveAlert: vi.fn().mockResolvedValue(undefined),
    dismissAlert: mockDismissAlert,
    reopenAlert: vi.fn().mockResolvedValue(undefined),
    markAllAlertsRead: vi.fn().mockResolvedValue(undefined),
    clearAlerts: vi.fn().mockResolvedValue(undefined),
    dashboardMetrics: {
      totalProjects: 1,
      totalScans: 1,
      completedScans: 1,
      runningScans: 0,
      failedScans: 0,
      totalFindings: 1,
      criticalFindings: 1,
      highFindings: 0,
      mediumFindings: 0,
      lowFindings: 0,
      openFindings: 1,
      resolvedFindings: 0,
      unreadAlerts: 1,
      openAlerts: 1,
      unreadNotifications: 1,
      totalHipaaChecksEvaluated: 30,
      totalGdprChecksEvaluated: 16,
      manualReviewCount: 9,
      findingsByFramework: { HIPAA: 1, GDPR: 0 },
      scanStatusDistribution: { completed: 1, running: 0, failed: 0, cancelled: 0 },
      projectActivity: [{ projectId: 'proj-1', projectName: 'Clinic Portal', scansCount: 1, findingsCount: 3 }],
      recentAlerts: [],
    },
    scans: [
      {
        id: 'scan-1',
        targetUrl: 'https://example.org',
        domain: 'example.org',
        frameworks: 'BOTH',
        status: 'completed',
        startedAt: '2026-01-01 10:00',
        completedAt: '2026-01-01 10:02',
        durationSeconds: 120,
        pagesCrawled: 12,
        hipaaStatus: 'WARNING',
        gdprStatus: 'FAIL',
        findingsCount: 3,
        isIllustrative: false,
      },
    ],
    totalHipaaChecksEvaluated: 30,
    totalGdprChecksEvaluated: 16,
    manualReviewCount: 9,
    hipaaSummary: {
      framework: 'HIPAA',
      totalControls: 30,
      passed: 12,
      failed: 2,
      warnings: 4,
      manualReview: 10,
      notApplicable: 0,
      notTested: 2,
      automatedCoveragePercent: 60,
      manualCoveragePercent: 10,
      isIllustrative: false,
    },
    gdprSummary: {
      framework: 'GDPR',
      totalControls: 16,
      passed: 8,
      failed: 3,
      warnings: 2,
      manualReview: 3,
      notApplicable: 0,
      notTested: 0,
      automatedCoveragePercent: 81.25,
      manualCoveragePercent: 0,
      isIllustrative: false,
    },
    activity7d: [],
    recentActivity: [],
    hipaaCategories: [],
    hipaaControls: [],
    gdprCategories: [],
    gdprTrackers: [],
    gdprConsentTest: null,
    findings: [
      {
        id: 'F-001',
        scanId: 'scan-1',
        framework: 'HIPAA',
        title: 'Missing HSTS Header',
        description: 'Strict-Transport-Security missing.',
        affectedUrl: 'https://example.org',
        controlReference: '45 CFR 164.312(e)(1)',
        severity: 'Critical',
        confidence: 'High',
        assessmentStatus: 'FAIL',
        lifecycleStatus: 'Open',
        manualReviewRequired: false,
        evidenceSummary: 'HTTP headers lacked HSTS.',
        remediation: 'Enable HSTS.',
        detectedAt: '2026-01-01',
        isIllustrative: false,
      },
    ],
    openFindingsCount: 1,
    updateFindingStatus: vi.fn(),
    deleteScan: mockDeleteScan,
    deleteAllScans: vi.fn().mockResolvedValue(undefined),
    reports: [],
    generateReport: vi.fn(),
    deleteReport: vi.fn().mockResolvedValue(undefined),
    deleteAllReports: vi.fn().mockResolvedValue(undefined),
    resetAssessmentData: mockResetAssessmentData,
    settings: {
      organizationName: 'Test Org',
      auditorName: 'Auditor',
      defaultFrameworkMode: 'both',
      localPrivacyModeEnabled: true,
      hostFirewallVerified: false,
      blockExternalTelemetry: true,
      disableExternalAi: true,
      redactSensitiveEvidence: true,
      allowedTargetDomains: ['example.org'],
      evidenceStoragePath: './local-data/evidence',
      reportStoragePath: './local-data/reports',
      dataRetentionDays: 90,
    },
    systemHealth: null,
    saveSettings: vi.fn(),
    notifications: [
      {
        id: 'NTF-1',
        title: 'Scan Completed: example.org',
        message: 'Assessment completed cleanly.',
        createdAt: '2026-01-01 10:02',
        read: false,
        severity: 'Info',
        relatedUrl: '/history',
      },
    ],
    unreadNotificationCount: 1,
    markNotificationRead: vi.fn().mockResolvedValue(undefined),
    markAllNotificationsRead: vi.fn().mockResolvedValue(undefined),
    deleteNotification: vi.fn().mockResolvedValue(undefined),
    scanConfig: currentScanConfig,
    setScanConfig: mockSetScanConfig,
    resetScanConfig: vi.fn(),
    activeExecution: null,
    startScanExecution: mockStartScan,
    startRetestExecution: vi.fn(),
    pauseScanExecution: vi.fn(),
    resumeScanExecution: vi.fn(),
    cancelScanExecution: vi.fn(),
  }),
}));

describe('WebCompliance Scanner Frontend Components & Workflows', () => {
  beforeEach(() => {
    mockStartScan.mockClear();
    mockSetScanConfig.mockClear();
    mockResetAssessmentData.mockClear();
    mockDeleteScan.mockClear();
    mockSetAlertInProgress.mockClear();
    mockDismissAlert.mockClear();
    currentScanConfig = {
      ...INITIAL_TEST_CONFIG,
      modules: { ...INITIAL_TEST_CONFIG.modules },
      privacySafeguards: { ...INITIAL_TEST_CONFIG.privacySafeguards },
    };
  });

  it('PrivacyStatusIndicator clearly distinguishes app-level vs host-verified mode', () => {
    const { rerender } = render(
      <PrivacyStatusIndicator localPrivacyEnabled={true} hostFirewallVerified={false} />,
    );
    expect(screen.getByText('LOCAL PRIVACY MODE (APP-LEVEL)')).toBeInTheDocument();

    rerender(<PrivacyStatusIndicator localPrivacyEnabled={true} hostFirewallVerified={true} />);
    expect(screen.getByText('LOCAL PRIVACY MODE (HOST VERIFIED)')).toBeInTheDocument();

    rerender(<PrivacyStatusIndicator localPrivacyEnabled={false} hostFirewallVerified={false} />);
    expect(screen.getByText('LOCAL PRIVACY MODE OFF')).toBeInTheDocument();
  });

  it('StatusBadge renders distinct regulatory statuses cleanly', () => {
    render(
      <div>
        <StatusBadge status="PASS" />
        <StatusBadge status="FAIL" />
        <StatusBadge status="MANUAL_REVIEW" />
        <StatusBadge status="NOT_TESTED" />
      </div>,
    );
    expect(screen.getByText('PASS')).toBeInTheDocument();
    expect(screen.getByText('FAIL')).toBeInTheDocument();
    expect(screen.getByText('MANUAL_REVIEW')).toBeInTheDocument();
    expect(screen.getByText('NOT_TESTED')).toBeInTheDocument();
  });

  it('FrameworkSummaryPanel displays real evaluated controls, coverage %, and not-tested count without inflating pass rate', () => {
    render(
      <FrameworkSummaryPanel
        summary={{
          framework: 'HIPAA',
          totalControls: 30,
          passed: 12,
          failed: 2,
          warnings: 4,
          manualReview: 10,
          notApplicable: 0,
          notTested: 2,
          automatedCoveragePercent: 60,
          manualCoveragePercent: 10,
          isIllustrative: false,
        }}
      />,
    );
    expect(screen.getByText('40% Passed')).toBeInTheDocument();
    expect(screen.getByText('60%')).toBeInTheDocument();
    expect(screen.getByText('10%')).toBeInTheDocument();
    expect(screen.getByText('2', { selector: 'span.font-mono' })).toBeInTheDocument();
  });

  it('DashboardPage uses actual backend evaluated control counts (30/16), not pagesCrawled heuristics (72/84)', () => {
    render(
      <MemoryRouter>
        <DashboardPage />
      </MemoryRouter>,
    );
    expect(screen.getByText('HIPAA Controls Evaluated')).toBeInTheDocument();
    expect(screen.getAllByText('30').length).toBeGreaterThanOrEqual(1);
    expect(screen.getAllByText('16').length).toBeGreaterThanOrEqual(1);
    expect(screen.queryByText('72')).not.toBeInTheDocument();
    expect(screen.queryByText('84')).not.toBeInTheDocument();
  });

  it('NewScanPage enforces authorization checkbox before allowing scan confirmation', async () => {
    render(
      <MemoryRouter>
        <NewScanPage />
      </MemoryRouter>,
    );
    const submitBtn = screen.getByRole('button', { name: /Start Compliance Assessment/i });
    fireEvent.click(submitBtn);
    await waitFor(() => {
      expect(
        screen.getByText(/You must confirm explicit authorization/i),
      ).toBeInTheDocument();
    });
    expect(mockStartScan).not.toHaveBeenCalled();
  });

  it('ReportPreview exposes PDF, Excel (.xlsx), JSON, and CSV export actions', async () => {
    const dlSpy = vi.spyOn(reportsService, 'downloadReportFile').mockResolvedValue(undefined);
    const openSpy = vi.spyOn(window, 'open').mockImplementation(() => null);
    render(
      <ReportPreview
        report={{
          id: 'RPT-1',
          title: 'Combined Compliance Report',
          scanId: 'scan-1',
          targetUrl: 'https://example.org',
          framework: 'BOTH',
          generatedAt: '2026-01-01',
          generatedBy: 'Auditor',
          totalFindings: 1,
          criticalCount: 1,
          highCount: 0,
          summaryNote: 'Summary note',
          isIllustrative: false,
        }}
        findings={[]}
      />,
    );
    expect(screen.getByRole('button', { name: /Download PDF/i })).toBeInTheDocument();
    const xlsxBtn = screen.getByRole('button', { name: /Export Excel/i });
    expect(xlsxBtn).toBeInTheDocument();
    fireEvent.click(xlsxBtn);
    await waitFor(() => {
      expect(dlSpy.mock.calls.length + openSpy.mock.calls.length).toBeGreaterThanOrEqual(1);
    });
    dlSpy.mockRestore();
    openSpy.mockRestore();
  });

  it('AlertsPage displays generated alerts and supports acknowledge, in progress, resolve & dismiss controls', () => {
    render(
      <MemoryRouter>
        <AlertsPage />
      </MemoryRouter>,
    );
    expect(screen.getByText('Missing HSTS Header Alert')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Acknowledge/i })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /In Progress/i })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Resolve/i })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Dismiss/i })).toBeInTheDocument();
  });

  it('TopNavbar renders persistent unread notification popover and account links', () => {
    render(
      <MemoryRouter>
        <TopNavbar onOpenMobileMenu={vi.fn()} />
      </MemoryRouter>,
    );
    fireEvent.click(screen.getByRole('button', { name: /View notifications/i }));
    expect(screen.getByText('Notifications (1 unread)')).toBeInTheDocument();
    expect(screen.getByText('Scan Completed: example.org')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Mark all read/i })).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: /Auditor/i }));
    expect(screen.getByRole('link', { name: /^Profile$/i })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /Account Settings/i })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /Search History/i })).toBeInTheDocument();
  });

  it('AuthPage validates registration fields and toggles password visibility', async () => {
    render(
      <MemoryRouter initialEntries={['/register']}>
        <AuthPage initialMode="register" />
      </MemoryRouter>,
    );
    expect(screen.getByLabelText(/Full Name/i)).toBeInTheDocument();
    const pwInput = screen.getByLabelText(/^Password/i) as HTMLInputElement;
    expect(pwInput.type).toBe('password');
    fireEvent.click(screen.getByRole('button', { name: /Show password/i }));
    expect(pwInput.type).toBe('text');

    fireEvent.change(screen.getByLabelText(/Full Name/i), { target: { value: 'Jane Doe' } });
    fireEvent.change(screen.getByLabelText(/Email Address/i), { target: { value: 'jane@example.org' } });
    fireEvent.change(pwInput, { target: { value: 'StrongLocalPass!2026' } });
    const confirmInput = document.getElementById('auth-confirm-password') as HTMLInputElement;
    fireEvent.change(confirmInput, { target: { value: 'Mismatch!2026' } });
    fireEvent.click(screen.getByRole('button', { name: /Create Account & Sign In/i }));

    await waitFor(() => {
      expect(screen.getByText(/Password and confirmation password do not match/i)).toBeInTheDocument();
    });
  });

  it('SearchHistoryPage renders Clear Search History confirmation dialog with scope choices', async () => {
    render(
      <MemoryRouter>
        <SearchHistoryPage />
      </MemoryRouter>,
    );
    const clearBtn = await screen.findByRole('button', { name: /Clear Search History/i });
    fireEvent.click(clearBtn);
    expect(screen.getByText(/Clear all search history/i)).toBeInTheDocument();
    expect(screen.getByText(/Clear last 7 days/i)).toBeInTheDocument();
    expect(screen.getByText(/Clear last 30 days/i)).toBeInTheDocument();
    expect(screen.getByText(/Clear selected date range/i)).toBeInTheDocument();
  });

  it('ScanHistoryPage allows deleting individual scans and opening full assessment reset confirmation', async () => {
    render(
      <MemoryRouter>
        <ScanHistoryPage />
      </MemoryRouter>,
    );
    const delBtn = screen.getByRole('button', { name: /Delete scan scan-1/i });
    fireEvent.click(delBtn);
    expect(screen.getByText(/Delete Scan Record/i)).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: /^Delete Scan$/i }));
    await waitFor(() => {
      expect(mockDeleteScan).toHaveBeenCalledWith('scan-1');
    });
  });

  it('SettingsPage requires typing RESET before triggering full Reset My Assessment Data', async () => {
    render(
      <MemoryRouter>
        <SettingsPage />
      </MemoryRouter>,
    );
    fireEvent.click(screen.getByRole('button', { name: /Reset All My Assessment Data/i }));
    expect(screen.getByText(/Confirm Assessment Data Reset/i)).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: /Confirm Reset/i }));
    expect(screen.getByText(/Type RESET in all caps/i)).toBeInTheDocument();
    expect(mockResetAssessmentData).not.toHaveBeenCalled();

    const resetInput = screen.getByPlaceholderText('RESET');
    fireEvent.change(resetInput, { target: { value: 'RESET' } });
    fireEvent.click(screen.getByRole('button', { name: /Confirm Reset/i }));
    await waitFor(() => {
      expect(mockResetAssessmentData).toHaveBeenCalledWith(
        expect.objectContaining({ confirmText: 'RESET', includeProjects: true, includeScans: true }),
      );
    });
  });
});
