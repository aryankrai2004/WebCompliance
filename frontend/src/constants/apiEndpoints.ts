export const API_ENDPOINTS = {
  HEALTH: '/api/v1/health',
  AUTH_REGISTER: '/api/v1/auth/register',
  AUTH_LOGIN: '/api/v1/auth/login',
  AUTH_LOGOUT: '/api/v1/auth/logout',
  AUTH_REFRESH: '/api/v1/auth/refresh',
  AUTH_ME: '/api/v1/auth/me',
  AUTH_VERIFY_EMAIL: '/api/v1/auth/verify-email',
  AUTH_RESEND_VERIFICATION: '/api/v1/auth/resend-verification',
  AUTH_SESSIONS: '/api/v1/auth/sessions',
  AUTH_SESSIONS_OTHERS: '/api/v1/auth/sessions/others',
  AUTH_SESSION_REVOKE: (sessionId: string) => `/api/v1/auth/sessions/${encodeURIComponent(sessionId)}`,
  USERS_ME: '/api/v1/users/me',
  USERS_ME_PASSWORD: '/api/v1/users/me/password',
  SEARCH_HISTORY: '/api/v1/search-history',
  SEARCH_HISTORY_DETAIL: (historyId: string) =>
    `/api/v1/search-history/${encodeURIComponent(historyId)}`,
  SEARCH_HISTORY_OLDER_THAN: (days: number) => `/api/v1/search-history/older-than/${days}`,
  DASHBOARD_SUMMARY: '/api/v1/dashboard/summary',
  DASHBOARD_SUMMARY_QUERY: (params?: { days?: number; projectId?: string }) => {
    const q = new URLSearchParams();
    if (params?.days) q.set('days', String(params.days));
    if (params?.projectId && params.projectId !== 'ALL') q.set('project_id', params.projectId);
    const qs = q.toString();
    return qs ? `/api/v1/dashboard/summary?${qs}` : '/api/v1/dashboard/summary';
  },
  PROJECTS: '/api/v1/projects',
  PROJECT_DETAIL: (projectId: string) => `/api/v1/projects/${encodeURIComponent(projectId)}`,
  APPLICABILITY: '/api/v1/applicability',
  SCANS: '/api/v1/scans',
  SCAN_VALIDATE_URL: '/api/v1/scans/validate-url',
  SCAN_COMPARE: (baseline: string, current: string) =>
    `/api/v1/scans/compare?baseline=${encodeURIComponent(baseline)}&current=${encodeURIComponent(current)}`,
  SCAN_DETAIL: (scanId: string) => `/api/v1/scans/${encodeURIComponent(scanId)}`,
  SCAN_PROGRESS: (scanId: string) => `/api/v1/scans/${encodeURIComponent(scanId)}/progress`,
  SCAN_PAUSE: (scanId: string) => `/api/v1/scans/${encodeURIComponent(scanId)}/pause`,
  SCAN_RESUME: (scanId: string) => `/api/v1/scans/${encodeURIComponent(scanId)}/resume`,
  SCAN_CANCEL: (scanId: string) => `/api/v1/scans/${encodeURIComponent(scanId)}/cancel`,
  SCAN_RETEST: (scanId: string) => `/api/v1/scans/${encodeURIComponent(scanId)}/retest`,
  HIPAA_ASSESSMENT: '/api/v1/compliance/hipaa',
  GDPR_ASSESSMENT: '/api/v1/compliance/gdpr',
  FINDINGS: '/api/v1/findings',
  FINDING_DETAIL: (findingId: string) => `/api/v1/findings/${encodeURIComponent(findingId)}`,
  FINDING_COMMENTS: (findingId: string) => `/api/v1/findings/${encodeURIComponent(findingId)}/comments`,
  FINDING_HISTORY: (findingId: string) => `/api/v1/findings/${encodeURIComponent(findingId)}/history`,
  ALERTS: '/api/v1/alerts',
  ALERT_DETAIL: (alertId: string) => `/api/v1/alerts/${encodeURIComponent(alertId)}`,
  ALERT_ACK: (alertId: string) => `/api/v1/alerts/${encodeURIComponent(alertId)}/acknowledge`,
  ALERT_RESOLVE: (alertId: string) => `/api/v1/alerts/${encodeURIComponent(alertId)}/resolve`,
  ALERT_REOPEN: (alertId: string) => `/api/v1/alerts/${encodeURIComponent(alertId)}/reopen`,
  NOTIFICATIONS: '/api/v1/notifications',
  NOTIFICATION_READ: (notifId: string) => `/api/v1/notifications/${encodeURIComponent(notifId)}/read`,
  NOTIFICATIONS_READ_ALL: '/api/v1/notifications/read-all',
  NOTIFICATION_DELETE: (notifId: string) => `/api/v1/notifications/${encodeURIComponent(notifId)}`,
  MANUAL_EVIDENCE: '/api/v1/evidence/manual',
  MANUAL_EVIDENCE_UPLOAD: (evidenceId: string) =>
    `/api/v1/evidence/manual/${encodeURIComponent(evidenceId)}/upload`,
  MANUAL_EVIDENCE_DOWNLOAD: (evidenceId: string) =>
    `/api/v1/evidence/manual/${encodeURIComponent(evidenceId)}/download`,
  MANUAL_EVIDENCE_REVIEW: (evidenceId: string) =>
    `/api/v1/evidence/manual/${encodeURIComponent(evidenceId)}/review`,
  DSAR: '/api/v1/dsar',
  SCHEDULES: '/api/v1/schedules',
  SCHEDULE_DETAIL: (scheduleId: string) => `/api/v1/schedules/${encodeURIComponent(scheduleId)}`,
  REPORTS: '/api/v1/reports',
  REPORT_EXPORT: (reportId: string, format: 'pdf' | 'xlsx' | 'json' | 'csv') =>
    `/api/v1/reports/${encodeURIComponent(reportId)}/download?format=${format}`,
  SETTINGS: '/api/v1/settings',
} as const;
