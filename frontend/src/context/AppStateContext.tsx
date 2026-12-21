import React, { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState } from 'react';
import type {
  ActivityFeedItem,
  AppNotification,
  AppSettings,
  ApplicabilityRecord,
  AuthUser,
  ConsentTestSummary,
  ControlCheckItem,
  DashboardMetrics,
  DsarRecord,
  Finding,
  FindingLifecycleStatus,
  Framework,
  FrameworkSummary,
  GdprCategoryMetric,
  GdprTrackerIndicator,
  HipaaCategorySummary,
  ManualEvidenceRecord,
  ProjectRecord,
  ReportRecord,
  ResetAssessmentDataInput,
  ResetAssessmentDataResult,
  ScanConfiguration,
  ScanExecutionState,
  ScanRecord,
  ScanScheduleRecord,
  ScanStageStep,
  SecurityAlert,
  SystemHealth,
} from '../types/compliance';
import { apiConfig, registerSessionExpiredHandler } from '../services/apiClient';
import { authService } from '../services/authService';
import { scanService } from '../services/scanService';
import { hipaaService } from '../services/hipaaService';
import { gdprService } from '../services/gdprService';
import { findingsService } from '../services/findingsService';
import { reportsService } from '../services/reportsService';
import { settingsService } from '../services/settingsService';
import { governanceService } from '../services/governanceService';
import { ILLUSTRATIVE_NOTIFICATIONS } from '../services/mockData/scans.mock';
import { formatIsoTimestamp, validateTargetUrl } from '../utils/formatters';

interface AppStateContextValue {
  isLoading: boolean;
  errorMessage: string | null;
  reloadAll: (params?: { days?: number; projectId?: string }) => Promise<void>;

  authStatus: 'checking' | 'authenticated' | 'unauthenticated';
  authUser: AuthUser | null;
  setAuthUser: React.Dispatch<React.SetStateAction<AuthUser | null>>;
  completeAuthSession: (user: AuthUser) => Promise<void>;
  refreshAuthUser: () => Promise<AuthUser | null>;
  logout: () => Promise<void>;

  projects: ProjectRecord[];
  applicabilityRecords: ApplicabilityRecord[];
  manualEvidence: ManualEvidenceRecord[];
  dsarRecords: DsarRecord[];
  schedules: ScanScheduleRecord[];

  alerts: SecurityAlert[];
  openAlertsCount: number;
  unreadAlertsCount: number;
  acknowledgeAlert: (alertId: string, note?: string) => Promise<void>;
  setAlertInProgress: (alertId: string, note?: string) => Promise<void>;
  resolveAlert: (alertId: string, note?: string) => Promise<void>;
  dismissAlert: (alertId: string, note?: string) => Promise<void>;
  reopenAlert: (alertId: string, note?: string) => Promise<void>;
  markAllAlertsRead: () => Promise<void>;
  clearAlerts: () => Promise<void>;

  scans: ScanRecord[];
  deleteScan: (scanId: string) => Promise<void>;
  deleteAllScans: () => Promise<void>;
  dashboardMetrics: DashboardMetrics | null;
  totalHipaaChecksEvaluated: number;
  totalGdprChecksEvaluated: number;
  manualReviewCount: number;
  hipaaSummary: FrameworkSummary | null;
  gdprSummary: FrameworkSummary | null;
  activity7d: Array<{ day: string; label: string; scans: number }>;
  recentActivity: ActivityFeedItem[];

  hipaaCategories: HipaaCategorySummary[];
  hipaaControls: ControlCheckItem[];

  gdprCategories: GdprCategoryMetric[];
  gdprTrackers: GdprTrackerIndicator[];
  gdprConsentTest: ConsentTestSummary | null;

  findings: Finding[];
  openFindingsCount: number;
  updateFindingStatus: (findingId: string, status: FindingLifecycleStatus) => Promise<void>;

  reports: ReportRecord[];
  generateReport: (input: { scanId: string; framework: Framework; title?: string }) => Promise<ReportRecord | null>;
  deleteReport: (reportId: string) => Promise<void>;
  deleteAllReports: () => Promise<void>;
  resetAssessmentData: (input: ResetAssessmentDataInput) => Promise<ResetAssessmentDataResult>;

  settings: AppSettings | null;
  systemHealth: SystemHealth | null;
  saveSettings: (next: AppSettings) => Promise<void>;

  notifications: AppNotification[];
  unreadNotificationCount: number;
  markNotificationRead: (notificationId: string) => Promise<void>;
  markAllNotificationsRead: () => Promise<void>;
  deleteNotification: (notificationId: string) => Promise<void>;

  scanConfig: ScanConfiguration;
  setScanConfig: React.Dispatch<React.SetStateAction<ScanConfiguration>>;
  resetScanConfig: () => void;

  activeExecution: ScanExecutionState | null;
  startScanExecution: (config: ScanConfiguration) => Promise<ScanExecutionState>;
  startRetestExecution: (baselineScanId: string) => Promise<ScanExecutionState>;
  pauseScanExecution: () => void;
  resumeScanExecution: () => void;
  cancelScanExecution: () => void;
}

const AppStateContext = createContext<AppStateContextValue | undefined>(undefined);

function buildInitialSteps(config: ScanConfiguration): ScanStageStep[] {
  const steps: ScanStageStep[] = [
    {
      id: 'scope',
      label: 'Scope & Authorization Verification',
      description: 'Validating authorized domain boundaries and local privacy safeguards.',
      status: 'completed',
    },
    {
      id: 'http',
      label: 'HTTP & TLS Transport Inspection',
      description: 'Inspecting HTTPS enforcement, HSTS, security headers, and TLS metadata.',
      status: 'in_progress',
    },
  ];
  if (config.modules.browserInspection || config.modules.cookieAndTrackerInspection) {
    steps.push({
      id: 'browser',
      label: 'Headless Browser & Consent Inspection',
      description: 'Evaluating DOM forms, pre-consent cookies, and consent state behavior.',
      status: 'pending',
    });
  }
  if (config.frameworkMode === 'hipaa' || config.frameworkMode === 'both') {
    steps.push({
      id: 'hipaa',
      label: 'HIPAA Technical Safeguard Checks',
      description: 'Checking session controls, transmission encryption, and PHI exposure indicators.',
      status: 'pending',
    });
  }
  if (config.frameworkMode === 'gdpr' || config.frameworkMode === 'both') {
    steps.push({
      id: 'gdpr',
      label: 'GDPR Consent & Privacy Disclosures',
      description: 'Checking privacy policy links, cookie consent controls, and data minimization.',
      status: 'pending',
    });
  }
  steps.push({
    id: 'evidence',
    label: 'Evidence Redaction & Local Packaging',
    description: 'Redacting sensitive tokens and writing local assessment summary.',
    status: 'pending',
  });
  return steps;
}

function frameworkFromMode(mode: ScanConfiguration['frameworkMode']): Framework {
  if (mode === 'hipaa') return 'HIPAA';
  if (mode === 'gdpr') return 'GDPR';
  return 'BOTH';
}

export const AppStateProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [isLoading, setIsLoading] = useState(true);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [authStatus, setAuthStatus] = useState<'checking' | 'authenticated' | 'unauthenticated'>(
    apiConfig.useMockData ? 'authenticated' : 'checking',
  );
  const [authUser, setAuthUser] = useState<AuthUser | null>(null);

  const [projects, setProjects] = useState<ProjectRecord[]>([]);
  const [applicabilityRecords, setApplicabilityRecords] = useState<ApplicabilityRecord[]>([]);
  const [manualEvidence, setManualEvidence] = useState<ManualEvidenceRecord[]>([]);
  const [dsarRecords, setDsarRecords] = useState<DsarRecord[]>([]);
  const [schedules, setSchedules] = useState<ScanScheduleRecord[]>([]);

  const [alerts, setAlerts] = useState<SecurityAlert[]>([]);
  const [openAlertsCount, setOpenAlertsCount] = useState(0);
  const [unreadAlertsCount, setUnreadAlertsCount] = useState(0);

  const [scans, setScans] = useState<ScanRecord[]>([]);
  const [dashboardMetrics, setDashboardMetrics] = useState<DashboardMetrics | null>(null);
  const [totalHipaaChecksEvaluated, setTotalHipaaChecksEvaluated] = useState(0);
  const [totalGdprChecksEvaluated, setTotalGdprChecksEvaluated] = useState(0);
  const [manualReviewCount, setManualReviewCount] = useState(0);
  const [hipaaSummary, setHipaaSummary] = useState<FrameworkSummary | null>(null);
  const [gdprSummary, setGdprSummary] = useState<FrameworkSummary | null>(null);
  const [activity7d, setActivity7d] = useState<Array<{ day: string; label: string; scans: number }>>([]);
  const [recentActivity, setRecentActivity] = useState<ActivityFeedItem[]>([]);

  const [hipaaCategories, setHipaaCategories] = useState<HipaaCategorySummary[]>([]);
  const [hipaaControls, setHipaaControls] = useState<ControlCheckItem[]>([]);

  const [gdprCategories, setGdprCategories] = useState<GdprCategoryMetric[]>([]);
  const [gdprTrackers, setGdprTrackers] = useState<GdprTrackerIndicator[]>([]);
  const [gdprConsentTest, setGdprConsentTest] = useState<ConsentTestSummary | null>(null);

  const [findings, setFindings] = useState<Finding[]>([]);
  const [reports, setReports] = useState<ReportRecord[]>([]);

  const [settings, setSettings] = useState<AppSettings | null>(null);
  const [systemHealth, setSystemHealth] = useState<SystemHealth | null>(null);
  const [notifications, setNotifications] = useState<AppNotification[]>(
    apiConfig.useMockData ? ILLUSTRATIVE_NOTIFICATIONS : [],
  );
  const [backendUnreadNotifCount, setBackendUnreadNotifCount] = useState(0);

  const [scanConfig, setScanConfig] = useState<ScanConfiguration>(() =>
    scanService.getDefaultConfiguration(),
  );

  const [activeExecution, setActiveExecution] = useState<ScanExecutionState | null>(null);
  const completedRecordedRef = useRef<string | null>(null);
  const filterParamsRef = useRef<{ days?: number; projectId?: string }>({});

  const clearWorkspaceState = useCallback(() => {
    setAuthUser(null);
    setAuthStatus('unauthenticated');
    setProjects([]);
    setApplicabilityRecords([]);
    setManualEvidence([]);
    setDsarRecords([]);
    setSchedules([]);
    setAlerts([]);
    setOpenAlertsCount(0);
    setUnreadAlertsCount(0);
    setScans([]);
    setDashboardMetrics(null);
    setTotalHipaaChecksEvaluated(0);
    setTotalGdprChecksEvaluated(0);
    setManualReviewCount(0);
    setHipaaSummary(null);
    setGdprSummary(null);
    setActivity7d([]);
    setRecentActivity([]);
    setHipaaCategories([]);
    setHipaaControls([]);
    setGdprCategories([]);
    setGdprTrackers([]);
    setGdprConsentTest(null);
    setFindings([]);
    setReports([]);
    setSettings(null);
    setNotifications(apiConfig.useMockData ? ILLUSTRATIVE_NOTIFICATIONS : []);
    setBackendUnreadNotifCount(0);
    setActiveExecution(null);
    setErrorMessage(null);
  }, []);

  const reloadAll = useCallback(async (params?: { days?: number; projectId?: string }) => {
    if (params) {
      filterParamsRef.current = params;
    }
    const activeParams = params ?? filterParamsRef.current;

    setIsLoading(true);
    setErrorMessage(null);
    try {
      const settled = await Promise.allSettled([
        scanService.listScans(),
        scanService.getFrameworkSummaries(activeParams),
        hipaaService.getAssessment(),
        gdprService.getAssessment(),
        findingsService.listFindings(),
        reportsService.listReports(),
        settingsService.getSettings(),
        settingsService.getSystemHealth(),
        governanceService.listProjects(),
        governanceService.listApplicability(),
        governanceService.listManualEvidence(),
        governanceService.listDsarRecords(),
        governanceService.listSchedules(),
        governanceService.listAlerts(),
        governanceService.listNotifications(),
      ]);

      const firstCoreFailure = settled.slice(0, 8).find((r) => r.status === 'rejected');
      if (settled[0].status === 'fulfilled') setScans(settled[0].value);
      if (settled[1].status === 'fulfilled') {
        const s = settled[1].value;
        setTotalHipaaChecksEvaluated(s.totalHipaaChecksEvaluated ?? 0);
        setTotalGdprChecksEvaluated(s.totalGdprChecksEvaluated ?? 0);
        setManualReviewCount(s.manualReviewCount ?? 0);
        setHipaaSummary(s.hipaa);
        setGdprSummary(s.gdpr);
        setActivity7d(s.activity7d);
        setRecentActivity(s.recentActivity);
        setDashboardMetrics({
          totalProjects: s.totalProjects ?? 0,
          totalScans: s.totalScans ?? 0,
          completedScans: s.completedScans ?? 0,
          runningScans: s.runningScans ?? 0,
          failedScans: s.failedScans ?? 0,
          totalFindings: s.totalFindings ?? 0,
          criticalFindings: s.criticalFindings ?? 0,
          highFindings: s.highFindings ?? 0,
          mediumFindings: s.mediumFindings ?? 0,
          lowFindings: s.lowFindings ?? 0,
          openFindings: s.openFindings ?? 0,
          resolvedFindings: s.resolvedFindings ?? 0,
          unreadAlerts: s.unreadAlerts ?? 0,
          openAlerts: s.openAlerts ?? 0,
          unreadNotifications: s.unreadNotifications ?? 0,
          totalHipaaChecksEvaluated: s.totalHipaaChecksEvaluated ?? 0,
          totalGdprChecksEvaluated: s.totalGdprChecksEvaluated ?? 0,
          manualReviewCount: s.manualReviewCount ?? 0,
          findingsByFramework: s.findingsByFramework ?? { HIPAA: 0, GDPR: 0 },
          scanStatusDistribution: s.scanStatusDistribution ?? {
            completed: 0,
            running: 0,
            failed: 0,
            cancelled: 0,
          },
          projectActivity: s.projectActivity ?? [],
          recentAlerts: s.recentAlerts ?? [],
        });
      }
      if (settled[2].status === 'fulfilled') {
        setHipaaCategories(settled[2].value.categories);
        setHipaaControls(settled[2].value.controls);
      }
      if (settled[3].status === 'fulfilled') {
        setGdprCategories(settled[3].value.categories);
        setGdprTrackers(settled[3].value.trackers);
        setGdprConsentTest(settled[3].value.consentTest ?? null);
      }
      if (settled[4].status === 'fulfilled') setFindings(settled[4].value);
      if (settled[5].status === 'fulfilled') setReports(settled[5].value);
      if (settled[6].status === 'fulfilled') setSettings(settled[6].value);
      if (settled[7].status === 'fulfilled') setSystemHealth(settled[7].value);
      if (settled[8].status === 'fulfilled') setProjects(settled[8].value);
      if (settled[9].status === 'fulfilled') setApplicabilityRecords(settled[9].value);
      if (settled[10].status === 'fulfilled') setManualEvidence(settled[10].value);
      if (settled[11].status === 'fulfilled') setDsarRecords(settled[11].value);
      if (settled[12].status === 'fulfilled') setSchedules(settled[12].value);
      if (settled[13].status === 'fulfilled') {
        setAlerts(settled[13].value.items);
        setOpenAlertsCount(settled[13].value.openCount);
        setUnreadAlertsCount(settled[13].value.unreadCount);
      }
      if (settled[14].status === 'fulfilled' && !apiConfig.useMockData) {
        setNotifications(settled[14].value.items);
        setBackendUnreadNotifCount(settled[14].value.unreadCount);
      }

      if (firstCoreFailure && firstCoreFailure.status === 'rejected') {
        const reason = firstCoreFailure.reason;
        setErrorMessage(
          reason instanceof Error ? reason.message : 'Failed to load core workspace APIs.',
        );
      }
    } catch (err) {
      setErrorMessage(
        err instanceof Error ? err.message : 'Failed to load assessment workspace data.',
      );
    } finally {
      setIsLoading(false);
    }
  }, []);

  const completeAuthSession = useCallback(
    async (user: AuthUser) => {
      clearWorkspaceState();
      filterParamsRef.current = {};
      setAuthUser(user);
      setAuthStatus('authenticated');
      await reloadAll();
    },
    [clearWorkspaceState, reloadAll],
  );

  const refreshAuthUser = useCallback(async (): Promise<AuthUser | null> => {
    if (apiConfig.useMockData) return authUser;
    try {
      const me = await authService.me();
      setAuthUser(me);
      setAuthStatus('authenticated');
      return me;
    } catch {
      clearWorkspaceState();
      return null;
    }
  }, [authUser, clearWorkspaceState]);

  const logout = useCallback(async () => {
    try {
      await authService.logout();
    } catch {
      // ignore network errors during logout cleanup
    } finally {
      clearWorkspaceState();
    }
  }, [clearWorkspaceState]);

  useEffect(() => {
    registerSessionExpiredHandler(clearWorkspaceState);
    return () => registerSessionExpiredHandler(null);
  }, [clearWorkspaceState]);

  useEffect(() => {
    let active = true;
    const bootstrap = async () => {
      if (apiConfig.useMockData) {
        setAuthStatus('authenticated');
        await reloadAll();
        return;
      }
      setAuthStatus('checking');
      setIsLoading(true);
      try {
        const user = await authService.me();
        if (!active) return;
        setAuthUser(user);
        setAuthStatus('authenticated');
        await reloadAll();
      } catch {
        if (!active) return;
        clearWorkspaceState();
        setIsLoading(false);
      }
    };
    void bootstrap();
    return () => {
      active = false;
    };
  }, [reloadAll, clearWorkspaceState]);

  // Periodic background refresh of persistent notifications & alerts when backend is active & authenticated
  useEffect(() => {
    if (apiConfig.useMockData || authStatus !== 'authenticated') return;
    const interval = window.setInterval(() => {
      void governanceService.listNotifications().then((res) => {
        setNotifications(res.items);
        setBackendUnreadNotifCount(res.unreadCount);
      }).catch(() => {});
      void governanceService.listAlerts().then((res) => {
        setAlerts(res.items);
        setOpenAlertsCount(res.openCount);
        setUnreadAlertsCount(res.unreadCount);
      }).catch(() => {});
    }, 15000);
    return () => window.clearInterval(interval);
  }, [authStatus]);

  const acknowledgeAlert = useCallback(
    async (alertId: string, note = '') => {
      await governanceService.acknowledgeAlert(alertId, note);
      await reloadAll();
    },
    [reloadAll],
  );

  const setAlertInProgress = useCallback(
    async (alertId: string, note = '') => {
      await governanceService.patchAlert(alertId, { status: 'IN_PROGRESS', note });
      await reloadAll();
    },
    [reloadAll],
  );

  const resolveAlert = useCallback(
    async (alertId: string, note = '') => {
      await governanceService.resolveAlert(alertId, note);
      await reloadAll();
    },
    [reloadAll],
  );

  const dismissAlert = useCallback(
    async (alertId: string, note = '') => {
      await governanceService.dismissAlert(alertId, note);
      await reloadAll();
    },
    [reloadAll],
  );

  const reopenAlert = useCallback(
    async (alertId: string, note = '') => {
      await governanceService.reopenAlert(alertId, note);
      await reloadAll();
    },
    [reloadAll],
  );

  const markAllAlertsRead = useCallback(async () => {
    if (!apiConfig.useMockData) {
      await governanceService.markAllAlertsRead();
      await reloadAll();
      return;
    }
    setAlerts((prev) => prev.map((a) => ({ ...a, isRead: true })));
    setUnreadAlertsCount(0);
  }, [reloadAll]);

  const clearAlerts = useCallback(async () => {
    if (!apiConfig.useMockData) {
      await governanceService.clearAlerts();
      await reloadAll();
      return;
    }
    setAlerts([]);
    setOpenAlertsCount(0);
    setUnreadAlertsCount(0);
  }, [reloadAll]);

  const deleteScan = useCallback(
    async (scanId: string) => {
      if (!apiConfig.useMockData) {
        await scanService.deleteScan(scanId);
        await reloadAll();
        return;
      }
      setScans((prev) => prev.filter((s) => s.id !== scanId));
      setFindings((prev) => prev.filter((f) => f.scanId !== scanId));
      setReports((prev) => prev.filter((r) => r.scanId !== scanId));
    },
    [reloadAll],
  );

  const deleteAllScans = useCallback(async () => {
    if (!apiConfig.useMockData) {
      await scanService.deleteAllScans();
      await reloadAll();
      return;
    }
    setScans([]);
    setFindings([]);
    setReports([]);
  }, [reloadAll]);

  const startScanExecution = useCallback(
    async (config: ScanConfiguration): Promise<ScanExecutionState> => {
      if (!apiConfig.useMockData) {
        const created = await scanService.createScan(config);
        completedRecordedRef.current = null;
        setActiveExecution(created);
        return created;
      }

      const scanId = `SCN-SIM-${Math.floor(1000 + Math.random() * 9000)}`;
      const steps = buildInitialSteps(config);
      const frameworks = frameworkFromMode(config.frameworkMode);
      const startedAt = formatIsoTimestamp();
      const initial: ScanExecutionState = {
        scanId,
        targetUrl: config.targetUrl.trim(),
        frameworks,
        status: 'running',
        progressPercent: Math.round((1 / steps.length) * 100),
        currentStage: steps[1]?.label ?? steps[0]?.label ?? 'Initializing',
        startedAt,
        elapsedSeconds: 1,
        pagesScanned: 4,
        totalPagesPlanned: config.maxPages,
        steps,
        logs: [
          {
            id: `log-${Date.now()}-1`,
            timestamp: startedAt,
            level: 'PASS',
            stage: 'Scope & Authorization',
            message: `Verified authorization confirmation for ${config.targetUrl.trim()} (Simulated UI Workflow).`,
          },
        ],
      };
      completedRecordedRef.current = null;
      setActiveExecution(initial);
      return initial;
    },
    [],
  );

  const startRetestExecution = useCallback(
    async (baselineScanId: string): Promise<ScanExecutionState> => {
      const created = await scanService.retestScan(baselineScanId);
      completedRecordedRef.current = null;
      setActiveExecution(created);
      return created;
    },
    [],
  );

  useEffect(() => {
    if (
      !activeExecution ||
      (activeExecution.status !== 'running' && activeExecution.status !== 'paused')
    ) {
      return;
    }

    if (!apiConfig.useMockData) {
      const pollTimer = window.setInterval(() => {
        void scanService
          .getScanProgress(activeExecution.scanId)
          .then((latest) => {
            setActiveExecution(latest);
            if (
              latest.status === 'completed' ||
              latest.status === 'failed' ||
              latest.status === 'cancelled'
            ) {
              void reloadAll();
            }
          })
          .catch(() => {
            // keep polling quietly
          });
      }, 1200);
      return () => window.clearInterval(pollTimer);
    }

    if (activeExecution.status !== 'running') {
      return;
    }

    const timer = window.setInterval(() => {
      setActiveExecution((prev) => {
        if (!prev || prev.status !== 'running') return prev;
        const nextElapsed = prev.elapsedSeconds + 1;
        const activeIdx = prev.steps.findIndex((s) => s.status === 'in_progress');
        const nextPages = Math.min(
          prev.totalPagesPlanned,
          prev.pagesScanned + Math.max(3, Math.floor(prev.totalPagesPlanned / 12)),
        );

        if (nextElapsed % 2 === 0 && activeIdx !== -1) {
          const updatedSteps = prev.steps.map((step, idx) => {
            if (idx === activeIdx) return { ...step, status: 'completed' as const };
            if (idx === activeIdx + 1) return { ...step, status: 'in_progress' as const };
            return step;
          });
          const completedCount = updatedSteps.filter((s) => s.status === 'completed').length;
          const allDone = completedCount === updatedSteps.length;
          const currentStep = updatedSteps[activeIdx + 1] ?? updatedSteps[activeIdx];
          const ts = formatIsoTimestamp();
          return {
            ...prev,
            elapsedSeconds: nextElapsed,
            pagesScanned: allDone ? prev.totalPagesPlanned : nextPages,
            progressPercent: Math.round((completedCount / updatedSteps.length) * 100),
            status: allDone ? 'completed' : 'running',
            currentStage: allDone ? 'Assessment Complete' : currentStep?.label ?? prev.currentStage,
            steps: updatedSteps,
            logs: [
              ...prev.logs,
              {
                id: `log-${Date.now()}-${nextElapsed}`,
                timestamp: ts,
                level: allDone ? 'PASS' : 'INFO',
                stage: prev.steps[activeIdx]?.label ?? 'Execution',
                message: allDone
                  ? 'Simulated local assessment finished.'
                  : `Completed "${prev.steps[activeIdx]?.label}"; starting "${currentStep?.label}".`,
              },
            ],
          };
        }

        return { ...prev, elapsedSeconds: nextElapsed, pagesScanned: nextPages };
      });
    }, 1000);

    return () => window.clearInterval(timer);
  }, [activeExecution?.status, activeExecution?.scanId, reloadAll]);

  useEffect(() => {
    if (
      !apiConfig.useMockData ||
      !activeExecution ||
      activeExecution.status !== 'completed' ||
      completedRecordedRef.current === activeExecution.scanId
    ) {
      return;
    }

    completedRecordedRef.current = activeExecution.scanId;
    const parsed = validateTargetUrl(activeExecution.targetUrl);
    const domain = parsed.hostname || activeExecution.targetUrl;
    const completedAt = formatIsoTimestamp();

    const newScanRecord: ScanRecord = {
      id: activeExecution.scanId,
      targetUrl: activeExecution.targetUrl,
      domain,
      frameworks: activeExecution.frameworks,
      startedAt: activeExecution.startedAt,
      completedAt,
      durationSeconds: activeExecution.elapsedSeconds,
      status: 'completed',
      hipaaStatus: activeExecution.frameworks === 'GDPR' ? 'NOT_APPLICABLE' : 'WARNING',
      gdprStatus: activeExecution.frameworks === 'HIPAA' ? 'NOT_APPLICABLE' : 'PASS',
      findingsCount: activeExecution.frameworks === 'GDPR' ? 1 : 2,
      pagesCrawled: activeExecution.pagesScanned,
      isIllustrative: true,
    };

    setScans((prev) => [newScanRecord, ...prev]);
  }, [activeExecution]);

  const pauseScanExecution = useCallback(() => {
    if (!apiConfig.useMockData && activeExecution) {
      void scanService.pauseScan(activeExecution.scanId).then(setActiveExecution);
      return;
    }
    setActiveExecution((prev) => {
      if (!prev || prev.status !== 'running') return prev;
      return {
        ...prev,
        status: 'paused',
        steps: prev.steps.map((s) =>
          s.status === 'in_progress' ? { ...s, status: 'paused' as const } : s,
        ),
      };
    });
  }, [activeExecution]);

  const resumeScanExecution = useCallback(() => {
    if (!apiConfig.useMockData && activeExecution) {
      void scanService.resumeScan(activeExecution.scanId).then(setActiveExecution);
      return;
    }
    setActiveExecution((prev) => {
      if (!prev || prev.status !== 'paused') return prev;
      return {
        ...prev,
        status: 'running',
        steps: prev.steps.map((s) =>
          s.status === 'paused' ? { ...s, status: 'in_progress' as const } : s,
        ),
      };
    });
  }, [activeExecution]);

  const cancelScanExecution = useCallback(() => {
    if (!apiConfig.useMockData && activeExecution) {
      void scanService.cancelScan(activeExecution.scanId).then(setActiveExecution);
      return;
    }
    setActiveExecution((prev) => {
      if (!prev || (prev.status !== 'running' && prev.status !== 'paused')) return prev;
      return {
        ...prev,
        status: 'cancelled',
        currentStage: 'Cancelled by Operator',
      };
    });
  }, [activeExecution]);

  const updateFindingStatus = useCallback(
    async (findingId: string, status: FindingLifecycleStatus) => {
      await findingsService.updateFindingStatus(findingId, status);
      setFindings((prev) =>
        prev.map((item) =>
          item.id === findingId ? { ...item, lifecycleStatus: status } : item,
        ),
      );
      if (!apiConfig.useMockData) {
        await reloadAll();
      }
    },
    [reloadAll],
  );

  const generateReport = useCallback(
    async (input: { scanId: string; framework: Framework; title?: string }): Promise<ReportRecord | null> => {
      if (!apiConfig.useMockData) {
        const created = await reportsService.generateReport(input);
        setReports((prev) => [created, ...prev]);
        void governanceService.listNotifications().then((res) => {
          setNotifications(res.items);
          setBackendUnreadNotifCount(res.unreadCount);
        }).catch(() => {});
        return created;
      }

      const targetScan = scans.find((s) => s.id === input.scanId);
      if (!targetScan) return null;

      const matchingFindings = findings.filter(
        (f) =>
          f.scanId === targetScan.id &&
          (input.framework === 'BOTH' || f.framework === input.framework),
      );

      const newReport: ReportRecord = {
        id: `RPT-${new Date().getFullYear()}-${Math.floor(1000 + Math.random() * 9000)}`,
        title:
          input.title?.trim() ||
          `${targetScan.domain} — ${input.framework === 'BOTH' ? 'Combined HIPAA & GDPR' : input.framework} Report`,
        scanId: targetScan.id,
        targetUrl: targetScan.targetUrl,
        framework: input.framework,
        generatedAt: formatIsoTimestamp(),
        generatedBy: settings?.auditorName || 'Compliance Auditor',
        totalFindings: matchingFindings.length || targetScan.findingsCount,
        criticalCount: matchingFindings.filter((f) => f.severity === 'Critical').length,
        highCount: matchingFindings.filter((f) => f.severity === 'High').length,
        summaryNote: 'Generated locally from workspace assessment data.',
        isIllustrative: targetScan.isIllustrative,
      };

      setReports((prev) => [newReport, ...prev]);
      return newReport;
    },
    [scans, findings, settings?.auditorName],
  );

  const deleteReport = useCallback(
    async (reportId: string) => {
      if (!apiConfig.useMockData) {
        await reportsService.deleteReport(reportId);
        await reloadAll();
        return;
      }
      setReports((prev) => prev.filter((r) => r.id !== reportId));
    },
    [reloadAll],
  );

  const deleteAllReports = useCallback(async () => {
    if (!apiConfig.useMockData) {
      await reportsService.deleteAllReports();
      await reloadAll();
      return;
    }
    setReports([]);
  }, [reloadAll]);

  const resetAssessmentData = useCallback(
    async (input: ResetAssessmentDataInput): Promise<ResetAssessmentDataResult> => {
      if (!apiConfig.useMockData) {
        const res = await authService.resetAssessmentData(input);
        setActiveExecution(null);
        await reloadAll();
        return res;
      }
      setProjects([]);
      setScans([]);
      setFindings([]);
      setReports([]);
      setAlerts([]);
      setNotifications([]);
      setOpenAlertsCount(0);
      setUnreadAlertsCount(0);
      setBackendUnreadNotifCount(0);
      setActiveExecution(null);
      return {
        resetCompleted: true,
        projectsDeleted: 0,
        scansDeleted: 0,
        findingsDeleted: 0,
        evidenceDeleted: 0,
        reportsDeleted: 0,
        alertsDeleted: 0,
        notificationsDeleted: 0,
        schedulesDeleted: 0,
        manualEvidenceDeleted: 0,
        dsarDeleted: 0,
        applicabilityDeleted: 0,
        searchHistoryDeleted: 0,
        filesRemoved: 0,
        warnings: [],
        message: 'Local workspace state reset.',
      };
    },
    [reloadAll],
  );

  const saveSettings = useCallback(async (next: AppSettings) => {
    const saved = await settingsService.saveSettings(next);
    setSettings(saved);
  }, []);

  const resetScanConfig = useCallback(() => {
    setScanConfig(scanService.getDefaultConfiguration());
  }, []);

  const markNotificationRead = useCallback(async (notificationId: string) => {
    if (!apiConfig.useMockData) {
      await governanceService.markNotificationRead(notificationId);
      const latest = await governanceService.listNotifications();
      setNotifications(latest.items);
      setBackendUnreadNotifCount(latest.unreadCount);
      return;
    }
    setNotifications((prev) =>
      prev.map((n) => (n.id === notificationId ? { ...n, read: true } : n)),
    );
  }, []);

  const markAllNotificationsRead = useCallback(async () => {
    if (!apiConfig.useMockData) {
      await governanceService.markAllNotificationsRead();
      setNotifications((prev) => prev.map((n) => ({ ...n, read: true })));
      setBackendUnreadNotifCount(0);
      return;
    }
    setNotifications((prev) => prev.map((n) => ({ ...n, read: true })));
  }, []);

  const deleteNotification = useCallback(async (notificationId: string) => {
    if (!apiConfig.useMockData) {
      await governanceService.deleteNotification(notificationId);
      const latest = await governanceService.listNotifications();
      setNotifications(latest.items);
      setBackendUnreadNotifCount(latest.unreadCount);
      return;
    }
    setNotifications((prev) => prev.filter((n) => n.id !== notificationId));
  }, []);

  const openFindingsCount = useMemo(
    () =>
      findings.filter(
        (f) => f.lifecycleStatus === 'Open' || f.lifecycleStatus === 'In Review',
      ).length,
    [findings],
  );

  const unreadNotificationCount = useMemo(
    () =>
      apiConfig.useMockData
        ? notifications.filter((n) => !n.read).length
        : backendUnreadNotifCount,
    [notifications, backendUnreadNotifCount],
  );

  const value: AppStateContextValue = {
    isLoading,
    errorMessage,
    reloadAll,
    authStatus,
    authUser,
    setAuthUser,
    completeAuthSession,
    refreshAuthUser,
    logout,
    projects,
    applicabilityRecords,
    manualEvidence,
    dsarRecords,
    schedules,
    alerts,
    openAlertsCount,
    unreadAlertsCount,
    acknowledgeAlert,
    setAlertInProgress,
    resolveAlert,
    dismissAlert,
    reopenAlert,
    markAllAlertsRead,
    clearAlerts,
    scans,
    deleteScan,
    deleteAllScans,
    dashboardMetrics,
    totalHipaaChecksEvaluated,
    totalGdprChecksEvaluated,
    manualReviewCount,
    hipaaSummary,
    gdprSummary,
    activity7d,
    recentActivity,
    hipaaCategories,
    hipaaControls,
    gdprCategories,
    gdprTrackers,
    gdprConsentTest,
    findings,
    openFindingsCount,
    updateFindingStatus,
    reports,
    generateReport,
    deleteReport,
    deleteAllReports,
    resetAssessmentData,
    settings,
    systemHealth,
    saveSettings,
    notifications,
    unreadNotificationCount,
    markNotificationRead,
    markAllNotificationsRead,
    deleteNotification,
    scanConfig,
    setScanConfig,
    resetScanConfig,
    activeExecution,
    startScanExecution,
    startRetestExecution,
    pauseScanExecution,
    resumeScanExecution,
    cancelScanExecution,
  };

  return <AppStateContext.Provider value={value}>{children}</AppStateContext.Provider>;
};

export function useAppState(): AppStateContextValue {
  const ctx = useContext(AppStateContext);
  if (!ctx) {
    throw new Error('useAppState must be used within AppStateProvider');
  }
  return ctx;
}
