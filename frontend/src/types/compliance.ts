export type Framework = 'HIPAA' | 'GDPR' | 'BOTH';
export type SingleFramework = 'HIPAA' | 'GDPR';

export type AssessmentStatus =
  | 'PASS'
  | 'FAIL'
  | 'WARNING'
  | 'NEEDS_REVIEW'
  | 'MANUAL_REVIEW'
  | 'NOT_TESTED'
  | 'NOT_APPLICABLE'
  | 'ERROR';

export type SeverityLevel = 'Critical' | 'High' | 'Medium' | 'Low';

export type ScanExecutionStatus =
  | 'idle'
  | 'running'
  | 'paused'
  | 'completed'
  | 'cancelled'
  | 'failed';

export type FindingLifecycleStatus = 'Open' | 'In Review' | 'Resolved' | 'Accepted Risk';

export interface FrameworkSummary {
  framework: SingleFramework;
  totalControls: number;
  passed: number;
  failed: number;
  warnings: number;
  manualReview: number;
  notApplicable: number;
  notTested?: number;
  automatedCoveragePercent?: number;
  manualCoveragePercent?: number;
  coveragePercent?: number;
  isIllustrative: boolean;
}

export interface ScanRecord {
  id: string;
  projectId?: string | null;
  parentScanId?: string | null;
  scanType?: string;
  targetUrl: string;
  domain: string;
  frameworks: Framework;
  startedAt: string;
  completedAt: string;
  durationSeconds: number;
  status: ScanExecutionStatus;
  hipaaStatus: AssessmentStatus;
  gdprStatus: AssessmentStatus;
  findingsCount: number;
  pagesCrawled: number;
  totalChecks?: number;
  passedChecks?: number;
  failedChecks?: number;
  warningChecks?: number;
  manualChecks?: number;
  notTestedChecks?: number;
  notApplicableChecks?: number;
  criticalFindings?: number;
  highFindings?: number;
  mediumFindings?: number;
  lowFindings?: number;
  errorMessage?: string | null;
  isIllustrative: boolean;
}

export interface EphemeralSyntheticAuthConfig {
  loginUrl: string;
  usernameField: string;
  passwordField: string;
  username: string;
  password: string;
  logoutUrl?: string;
  profileUrl?: string;
  crossAccountResourceUrl?: string;
  dsarExportUrl?: string;
}

export interface ScanConfiguration {
  projectId?: string;
  applicabilityId?: string;
  targetUrl: string;
  urlValidated: boolean;
  urlReachable: boolean | null;
  httpsEnabled: boolean | null;
  tlsSummary: string;
  authorizationConfirmed: boolean;
  authorizedTargetDomains: string;
  approvedThirdPartyDomains: string;
  maxPages: number;
  maxDepth: number;
  requestTimeoutMs: number;
  frameworkMode: 'hipaa' | 'gdpr' | 'both';
  openapiSpecRaw?: string;
  modules: {
    passiveAssessment: boolean;
    browserInspection: boolean;
    cookieAndTrackerInspection: boolean;
    apiEndpointInspection: boolean;
    syntheticAuthTesting: boolean;
    activeSecurityProbing?: boolean;
    allowZapActive?: boolean;
  };
  privacySafeguards: {
    localOnlyProcessing: boolean;
    noExternalAiApis: boolean;
    noCloudUploads: boolean;
    sensitiveDataRedaction: boolean;
    outboundScopeOnly: boolean;
  };
  syntheticAccount?: EphemeralSyntheticAuthConfig;
}

export interface ScanStageStep {
  id: string;
  label: string;
  description: string;
  status: 'completed' | 'in_progress' | 'pending' | 'paused' | 'cancelled';
}

export interface ScanLogEntry {
  id: string;
  timestamp: string;
  level: 'INFO' | 'WARN' | 'ERROR' | 'PASS';
  stage: string;
  message: string;
}

export interface ScanExecutionState {
  scanId: string;
  targetUrl: string;
  frameworks: Framework;
  status: ScanExecutionStatus;
  progressPercent: number;
  currentStage: string;
  startedAt: string;
  elapsedSeconds: number;
  pagesScanned: number;
  totalPagesPlanned: number;
  steps: ScanStageStep[];
  logs: ScanLogEntry[];
  consentSummary?: Record<string, unknown>;
  securitySummary?: Record<string, unknown>;
  syntheticAuthSummary?: Record<string, unknown>;
}

export interface ControlCheckItem {
  id: string;
  controlRef: string;
  category: string;
  safeguardType?: string;
  specificationType?: string;
  automationLevel?: string;
  title: string;
  description: string;
  status: AssessmentStatus;
  manualVerificationRequired: boolean;
  methodology?: string;
  expectedResult?: string;
  actualResult?: string;
  evidenceSummary: string;
  remediation: string;
  affectedUrl: string;
  retestStatus?: string;
  approvalStatus?: string;
  lastCheckedAt: string;
  isIllustrative: boolean;
}

export interface HipaaCategorySummary {
  id: string;
  name: string;
  safeguardType: string;
  cfrReference: string;
  passed: number;
  failed: number;
  warnings: number;
  manualReview: number;
}

export interface GdprTrackerIndicator {
  id: string;
  vendorName: string;
  domain: string;
  category: 'Analytics' | 'Advertising' | 'Support Widget' | 'CDN / Fonts' | 'Payment';
  storageType?: string;
  loadedPreConsent: boolean;
  postRejectBlocked?: boolean | null;
  cookiesSetCount: number;
  transferRegion: string;
  jurisdictionStatus?: string;
  transferDisclosureFound: boolean;
  status: AssessmentStatus;
}

export interface ConsentTestSummary {
  executed: boolean;
  bannerDetected: boolean;
  rejectButtonDetected: boolean;
  acceptButtonDetected: boolean;
  withdrawalControlDetected: boolean;
  initialCookiesCount: number;
  initialStorageKeysCount: number;
  preConsentThirdPartyCount: number;
  postRejectCookiesCount?: number | null;
  postRejectThirdPartyCount?: number | null;
  postAcceptCookiesCount?: number | null;
  postAcceptThirdPartyCount?: number | null;
  postWithdrawCookiesCount?: number | null;
  persistedAfterReload?: boolean | null;
}

export interface GdprCategoryMetric {
  id: string;
  name: string;
  articleRef: string;
  status: AssessmentStatus;
  summary: string;
  checksPassed: number;
  checksTotal: number;
}

export interface Finding {
  id: string;
  scanId: string;
  framework: SingleFramework;
  title: string;
  description: string;
  affectedUrl: string;
  controlReference: string;
  severity: SeverityLevel;
  confidence: 'High' | 'Medium' | 'Low';
  assessmentStatus: AssessmentStatus;
  lifecycleStatus: FindingLifecycleStatus;
  retestStatus?: string;
  manualReviewRequired: boolean;
  evidenceSummary: string;
  remediation: string;
  detectedAt: string;
  isIllustrative: boolean;
}

export interface FindingComment {
  id: string;
  findingId: string;
  authorName: string;
  comment: string;
  createdAt: string;
}

export interface FindingHistoryItem {
  id: string;
  findingId: string;
  actor: string;
  eventType: string;
  previousValue: string;
  newValue: string;
  notes: string;
  timestamp: string;
}

export interface ReportRecord {
  id: string;
  title: string;
  scanId: string;
  targetUrl: string;
  framework: Framework;
  generatedAt: string;
  generatedBy: string;
  totalFindings: number;
  criticalCount: number;
  highCount: number;
  summaryNote: string;
  isIllustrative: boolean;
}

export interface AppSettings {
  organizationName: string;
  auditorName: string;
  defaultFrameworkMode: 'hipaa' | 'gdpr' | 'both';
  localPrivacyModeEnabled: boolean;
  hostFirewallVerified: boolean;
  blockExternalTelemetry: boolean;
  disableExternalAi: boolean;
  redactSensitiveEvidence: boolean;
  allowedTargetDomains: string[];
  evidenceStoragePath: string;
  reportStoragePath: string;
  databasePath: string;
  retentionDays: number;
  autoPurgeExpiredScans: boolean;
}

export interface SystemHealth {
  frontendMode: 'local-standalone' | 'backend-connected';
  backendReachable: boolean;
  sqliteStatus: string;
  playwrightStatus: string;
  zapStatus?: string;
  privacyGuaranteeNote: string;
  lastCheckedAt: string;
}

export interface ActivityFeedItem {
  id: string;
  timestamp: string;
  type: 'scan_completed' | 'finding_flagged' | 'evidence_saved' | 'config_updated';
  message: string;
  meta: string;
  isIllustrative: boolean;
}

export interface AppNotification {
  id: string;
  userId?: string | null;
  projectId?: string | null;
  scanId?: string | null;
  alertId?: string | null;
  notificationType?: string;
  title: string;
  detail?: string;
  message?: string;
  timestamp?: string;
  createdAt?: string;
  readAt?: string | null;
  relatedUrl?: string;
  read: boolean;
  severity: 'info' | 'warning' | 'error' | string;
}

export interface AlertHistoryEntry {
  timestamp: string;
  actor: string;
  action: string;
  note: string;
}

export type AlertStatus = 'OPEN' | 'ACKNOWLEDGED' | 'IN_PROGRESS' | 'RESOLVED' | 'DISMISSED';

export interface SecurityAlert {
  id: string;
  userId?: string | null;
  projectId?: string | null;
  scanId?: string | null;
  findingId?: string | null;
  controlId: string;
  framework: string;
  title: string;
  description: string;
  severity: SeverityLevel;
  category: string;
  status: AlertStatus;
  assignedTo?: string | null;
  occurrenceCount?: number;
  relatedResource: string;
  isRead: boolean;
  createdAt: string;
  updatedAt: string;
  acknowledgedAt?: string | null;
  resolvedAt?: string | null;
  dismissedAt?: string | null;
  history: AlertHistoryEntry[];
}

export interface AlertSummary {
  total: number;
  open: number;
  acknowledged: number;
  inProgress: number;
  resolved: number;
  dismissed: number;
  critical: number;
  high: number;
  medium: number;
  low: number;
  unread: number;
}

export interface ResetAssessmentDataInput {
  confirmText?: string;
  includeProjects: boolean;
  includeScans: boolean;
  includeReports: boolean;
  includeAlerts: boolean;
  includeNotifications: boolean;
  includeSchedules: boolean;
  includeManualEvidence: boolean;
  includeDsar: boolean;
  includeApplicability: boolean;
  includeSearchHistory: boolean;
}

export interface ResetAssessmentDataResult {
  resetCompleted: boolean;
  projectsDeleted: number;
  scansDeleted: number;
  findingsDeleted: number;
  evidenceDeleted: number;
  reportsDeleted: number;
  alertsDeleted: number;
  notificationsDeleted: number;
  schedulesDeleted: number;
  manualEvidenceDeleted: number;
  dsarDeleted: number;
  applicabilityDeleted: number;
  searchHistoryDeleted: number;
  filesRemoved: number;
  warnings: string[];
  message: string;
}

export interface DashboardMetrics {
  totalProjects: number;
  totalScans: number;
  completedScans: number;
  runningScans: number;
  failedScans: number;
  totalFindings: number;
  criticalFindings: number;
  highFindings: number;
  mediumFindings: number;
  lowFindings: number;
  openFindings: number;
  resolvedFindings: number;
  unreadAlerts: number;
  openAlerts: number;
  unreadNotifications: number;
  totalHipaaChecksEvaluated: number;
  totalGdprChecksEvaluated: number;
  manualReviewCount: number;
  findingsByFramework: { HIPAA: number; GDPR: number };
  scanStatusDistribution: { completed: number; running: number; failed: number; cancelled: number };
  projectActivity: Array<{ projectId: string; projectName: string; scansCount: number; findingsCount: number }>;
  recentAlerts: SecurityAlert[];
}

export interface ProjectScopeInput {
  authorization_confirmed: boolean;
  authorized_domains: string[];
  approved_third_party_domains: string[];
  allowed_paths: string[];
  excluded_paths: string[];
  max_pages: number;
  max_depth: number;
  request_timeout_ms: number;
}

export interface ProjectRecord {
  id: string;
  name: string;
  description: string;
  target_url: string;
  domain: string;
  scope: ProjectScopeInput;
  scan_count: number;
  created_at: string;
  updated_at: string;
}

export interface ApplicabilityRecord {
  id: string;
  projectId?: string | null;
  organizationName: string;
  hipaaCoveredEntity: boolean;
  hipaaBusinessAssociate: boolean;
  hipaaHandlesEphi: boolean;
  hipaaHealthcareActivities: boolean;
  hipaaPhiOnBehalf: boolean;
  gdprEuEstablishment: boolean;
  gdprTargetsEuIndividuals: boolean;
  gdprMonitorsEuBehavior: boolean;
  gdprProcessesPersonalData: boolean;
  gdprSpecialCategoryData: boolean;
  gdprRole: 'Controller' | 'Processor' | 'Joint Controller';
  gdprInternationalTransfers: boolean;
  hipaaApplicable: string;
  gdprApplicable: string;
  recommendedFrameworkMode: 'hipaa' | 'gdpr' | 'both';
  hipaaRationale: string;
  gdprRationale: string;
  requiresLegalReview: boolean;
  createdAt: string;
}

export interface ManualEvidenceRecord {
  id: string;
  projectId?: string | null;
  scanId?: string | null;
  controlId: string;
  category: string;
  description: string;
  reviewerName: string;
  reviewStatus: string;
  approvalStatus: string;
  approvedBy?: string | null;
  approvedAt?: string | null;
  reviewerNotes: string;
  notes: string;
  expirationDate?: string | null;
  attachmentName?: string | null;
  attachmentSize?: number | null;
  createdAt: string;
}

export interface DsarRecord {
  id: string;
  projectId?: string | null;
  scanId?: string | null;
  rightType: 'Access' | 'Export' | 'Rectification' | 'Erasure' | 'Restriction' | 'Objection' | 'WithdrawConsent';
  targetEndpoint: string;
  executionMode: 'SYNTHETIC_API' | 'MANUAL_TRACKED';
  status: 'PENDING' | 'PASSED' | 'FAILED' | 'LEGAL_EXCEPTION' | 'NEEDS_REVIEW';
  dueWithinDays: number;
  legalExceptionNotes: string;
  responseSummary: string;
  createdAt: string;
}

export interface ScanScheduleRecord {
  id: string;
  projectId: string;
  cronExpression: string;
  frameworkMode: 'hipaa' | 'gdpr' | 'both';
  authorizationConfirmed: boolean;
  enabled: boolean;
  lastRunAt?: string | null;
  createdAt: string;
}

export interface ScanComparisonResult {
  baselineScanId: string;
  currentScanId: string;
  baselineDomain: string;
  currentDomain: string;
  resolvedCount: number;
  recurringCount: number;
  newCount: number;
  resolved: Array<{ controlId: string; framework: string; title: string; severity: string; previousFindingId: string }>;
  recurring: Array<{ controlId: string; framework: string; title: string; severity: string; findingId: string }>;
  newFindings: Array<{ controlId: string; framework: string; title: string; severity: string; findingId: string }>;
}

export interface AuthUser {
  id: string;
  username: string;
  email: string;
  full_name: string;
  role: string;
  is_active: boolean;
  is_verified: boolean;
  terms_accepted: boolean;
  created_at: string;
  updated_at: string;
  last_login_at?: string | null;
  search_history_retention_days?: number | null;
  current_session_id?: string | null;
}

export interface AuthSessionRecord {
  id: string;
  device_name: string;
  ip_address: string;
  created_at: string;
  last_activity_at: string;
  expires_at: string;
  revoked_at?: string | null;
  is_active: boolean;
  is_current: boolean;
}

export type SearchHistoryCategory =
  | 'general'
  | 'website_lookup'
  | 'scan_history'
  | 'findings'
  | 'projects'
  | 'hipaa_controls'
  | 'gdpr_controls'
  | 'alerts'
  | 'reports';

export interface SearchHistoryItem {
  id: string;
  user_id: string;
  query: string;
  category: SearchHistoryCategory | string;
  project_id?: string | null;
  scan_id?: string | null;
  created_at: string;
}

export interface SearchHistoryListResponse {
  items: SearchHistoryItem[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
  retention_days?: number | null;
}
