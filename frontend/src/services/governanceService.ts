import { API_ENDPOINTS } from '../constants/apiEndpoints';
import type {
  AppNotification,
  ApplicabilityRecord,
  AuthUser,
  DsarRecord,
  FindingComment,
  FindingHistoryItem,
  ManualEvidenceRecord,
  ProjectRecord,
  ProjectScopeInput,
  ScanScheduleRecord,
  SecurityAlert,
} from '../types/compliance';
import { apiConfig, apiRequest, setVolatileAccessToken } from './apiClient';

export const governanceService = {
  // --- Auth ---
  async register(input: {
    username: string;
    email: string;
    full_name: string;
    password: string;
  }): Promise<{ access_token: string; user: AuthUser }> {
    const res = await apiRequest<{ access_token: string; user: AuthUser }>(
      API_ENDPOINTS.AUTH_REGISTER,
      { method: 'POST', body: JSON.stringify(input) },
    );
    setVolatileAccessToken(res.access_token);
    return res;
  },

  async login(input: {
    username: string;
    password: string;
  }): Promise<{ access_token: string; user: AuthUser }> {
    const res = await apiRequest<{ access_token: string; user: AuthUser }>(
      API_ENDPOINTS.AUTH_LOGIN,
      { method: 'POST', body: JSON.stringify(input) },
    );
    setVolatileAccessToken(res.access_token);
    return res;
  },

  async logout(): Promise<void> {
    try {
      await apiRequest(API_ENDPOINTS.AUTH_LOGOUT, { method: 'POST' });
    } finally {
      setVolatileAccessToken(null);
    }
  },

  // --- Projects ---
  async listProjects(): Promise<ProjectRecord[]> {
    if (apiConfig.useMockData) return [];
    return apiRequest<ProjectRecord[]>(API_ENDPOINTS.PROJECTS);
  },

  async createProject(input: {
    name: string;
    description: string;
    target_url: string;
    scope: ProjectScopeInput;
  }): Promise<ProjectRecord> {
    return apiRequest<ProjectRecord>(API_ENDPOINTS.PROJECTS, {
      method: 'POST',
      body: JSON.stringify(input),
    });
  },

  async updateProject(
    projectId: string,
    input: {
      name?: string;
      description?: string;
      target_url?: string;
      scope?: ProjectScopeInput;
    },
  ): Promise<ProjectRecord> {
    return apiRequest<ProjectRecord>(API_ENDPOINTS.PROJECT_DETAIL(projectId), {
      method: 'PUT',
      body: JSON.stringify(input),
    });
  },

  async deleteProject(projectId: string): Promise<void> {
    await apiRequest<void>(API_ENDPOINTS.PROJECT_DETAIL(projectId), {
      method: 'DELETE',
    });
  },

  // --- Applicability ---
  async listApplicability(): Promise<ApplicabilityRecord[]> {
    if (apiConfig.useMockData) return [];
    return apiRequest<ApplicabilityRecord[]>(API_ENDPOINTS.APPLICABILITY);
  },

  async evaluateApplicability(
    input: Omit<
      ApplicabilityRecord,
      | 'id'
      | 'hipaaApplicable'
      | 'gdprApplicable'
      | 'recommendedFrameworkMode'
      | 'hipaaRationale'
      | 'gdprRationale'
      | 'requiresLegalReview'
      | 'createdAt'
    >,
  ): Promise<ApplicabilityRecord> {
    return apiRequest<ApplicabilityRecord>(API_ENDPOINTS.APPLICABILITY, {
      method: 'POST',
      body: JSON.stringify(input),
    });
  },

  // --- Manual Evidence ---
  async listManualEvidence(): Promise<ManualEvidenceRecord[]> {
    if (apiConfig.useMockData) return [];
    return apiRequest<ManualEvidenceRecord[]>(API_ENDPOINTS.MANUAL_EVIDENCE);
  },

  async createManualEvidence(input: {
    projectId?: string;
    scanId?: string;
    controlId: string;
    category: string;
    description: string;
    reviewerName: string;
    reviewStatus: 'PASS' | 'FAIL' | 'WARNING' | 'MANUAL_REVIEW';
    notes: string;
    expirationDate?: string;
  }): Promise<ManualEvidenceRecord> {
    return apiRequest<ManualEvidenceRecord>(API_ENDPOINTS.MANUAL_EVIDENCE, {
      method: 'POST',
      body: JSON.stringify(input),
    });
  },

  async uploadManualEvidenceFile(
    evidenceId: string,
    file: File,
  ): Promise<ManualEvidenceRecord> {
    const form = new FormData();
    form.append('file', file);
    return apiRequest<ManualEvidenceRecord>(
      API_ENDPOINTS.MANUAL_EVIDENCE_UPLOAD(evidenceId),
      { method: 'POST', body: form },
    );
  },

  getManualEvidenceDownloadUrl(evidenceId: string): string {
    return `${apiConfig.baseUrl}${API_ENDPOINTS.MANUAL_EVIDENCE_DOWNLOAD(evidenceId)}`;
  },

  async reviewManualEvidence(
    evidenceId: string,
    input: {
      approvalStatus: 'APPROVED' | 'REJECTED' | 'NEEDS_INFO';
      reviewStatus: 'PASS' | 'FAIL' | 'WARNING' | 'MANUAL_REVIEW';
      approvedBy: string;
      reviewerNotes: string;
    },
  ): Promise<ManualEvidenceRecord> {
    return apiRequest<ManualEvidenceRecord>(
      API_ENDPOINTS.MANUAL_EVIDENCE_REVIEW(evidenceId),
      { method: 'PATCH', body: JSON.stringify(input) },
    );
  },

  // --- Finding Comments & History ---
  async listFindingComments(findingId: string): Promise<FindingComment[]> {
    if (apiConfig.useMockData) return [];
    return apiRequest<FindingComment[]>(API_ENDPOINTS.FINDING_COMMENTS(findingId));
  },

  async addFindingComment(
    findingId: string,
    input: { authorName: string; comment: string },
  ): Promise<FindingComment> {
    return apiRequest<FindingComment>(API_ENDPOINTS.FINDING_COMMENTS(findingId), {
      method: 'POST',
      body: JSON.stringify(input),
    });
  },

  async listFindingHistory(findingId: string): Promise<FindingHistoryItem[]> {
    if (apiConfig.useMockData) return [];
    return apiRequest<FindingHistoryItem[]>(API_ENDPOINTS.FINDING_HISTORY(findingId));
  },

  // --- DSAR ---
  async listDsarRecords(): Promise<DsarRecord[]> {
    if (apiConfig.useMockData) return [];
    return apiRequest<DsarRecord[]>(API_ENDPOINTS.DSAR);
  },

  async createDsarRecord(input: Omit<DsarRecord, 'id' | 'createdAt'>): Promise<DsarRecord> {
    return apiRequest<DsarRecord>(API_ENDPOINTS.DSAR, {
      method: 'POST',
      body: JSON.stringify(input),
    });
  },

  // --- Schedules ---
  async listSchedules(): Promise<ScanScheduleRecord[]> {
    if (apiConfig.useMockData) return [];
    return apiRequest<ScanScheduleRecord[]>(API_ENDPOINTS.SCHEDULES);
  },

  async createSchedule(input: {
    projectId: string;
    cronExpression: string;
    frameworkMode: 'hipaa' | 'gdpr' | 'both';
    authorizationConfirmed: boolean;
    enabled: boolean;
  }): Promise<ScanScheduleRecord> {
    return apiRequest<ScanScheduleRecord>(API_ENDPOINTS.SCHEDULES, {
      method: 'POST',
      body: JSON.stringify(input),
    });
  },

  async deleteSchedule(scheduleId: string): Promise<void> {
    await apiRequest<void>(API_ENDPOINTS.SCHEDULE_DETAIL(scheduleId), {
      method: 'DELETE',
    });
  },

  // --- Security Alerts ---
  async listAlerts(filters?: {
    severity?: string;
    status?: string;
    project_id?: string;
    search?: string;
  }): Promise<{ items: SecurityAlert[]; total: number; openCount: number; unreadCount: number }> {
    if (apiConfig.useMockData) {
      return { items: [], total: 0, openCount: 0, unreadCount: 0 };
    }
    const q = new URLSearchParams();
    if (filters?.severity && filters.severity !== 'ALL') q.set('severity', filters.severity);
    if (filters?.status && filters.status !== 'ALL') q.set('status', filters.status);
    if (filters?.project_id && filters.project_id !== 'ALL') q.set('project_id', filters.project_id);
    if (filters?.search) q.set('search', filters.search);
    const qs = q.toString();
    return apiRequest<{ items: SecurityAlert[]; total: number; openCount: number; unreadCount: number }>(
      qs ? `${API_ENDPOINTS.ALERTS}?${qs}` : API_ENDPOINTS.ALERTS,
    );
  },

  async acknowledgeAlert(alertId: string, note = ''): Promise<SecurityAlert> {
    return apiRequest<SecurityAlert>(API_ENDPOINTS.ALERT_ACK(alertId), {
      method: 'POST',
      body: JSON.stringify({ note }),
    });
  },

  async resolveAlert(alertId: string, note = ''): Promise<SecurityAlert> {
    return apiRequest<SecurityAlert>(API_ENDPOINTS.ALERT_RESOLVE(alertId), {
      method: 'POST',
      body: JSON.stringify({ note }),
    });
  },

  async reopenAlert(alertId: string, note = ''): Promise<SecurityAlert> {
    return apiRequest<SecurityAlert>(API_ENDPOINTS.ALERT_REOPEN(alertId), {
      method: 'POST',
      body: JSON.stringify({ note }),
    });
  },

  // --- Persistent Notifications ---
  async listNotifications(): Promise<{ items: AppNotification[]; total: number; unreadCount: number }> {
    if (apiConfig.useMockData) {
      return { items: [], total: 0, unreadCount: 0 };
    }
    return apiRequest<{ items: AppNotification[]; total: number; unreadCount: number }>(
      API_ENDPOINTS.NOTIFICATIONS,
    );
  },

  async markNotificationRead(notificationId: string): Promise<AppNotification> {
    return apiRequest<AppNotification>(API_ENDPOINTS.NOTIFICATION_READ(notificationId), {
      method: 'POST',
    });
  },

  async markAllNotificationsRead(): Promise<{ marked_read: number }> {
    return apiRequest<{ marked_read: number }>(API_ENDPOINTS.NOTIFICATIONS_READ_ALL, {
      method: 'POST',
    });
  },

  async deleteNotification(notificationId: string): Promise<void> {
    await apiRequest<void>(API_ENDPOINTS.NOTIFICATION_DELETE(notificationId), {
      method: 'DELETE',
    });
  },
};
