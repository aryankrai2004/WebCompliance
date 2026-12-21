import { API_ENDPOINTS } from '../constants/apiEndpoints';
import type {
  AuthSessionRecord,
  AuthUser,
  ResetAssessmentDataInput,
  ResetAssessmentDataResult,
} from '../types/compliance';
import { apiConfig, apiRequest, setVolatileAccessToken } from './apiClient';

export interface AuthTokenPayload {
  access_token: string;
  token_type: string;
  expires_in: number;
  session_id: string;
  user: AuthUser;
  verification_status: string;
  dev_verification_token?: string | null;
}

export const authService = {
  async register(input: {
    full_name: string;
    email: string;
    username?: string;
    password: string;
    confirm_password: string;
    terms_accepted: boolean;
    device_name?: string;
  }): Promise<AuthTokenPayload> {
    const res = await apiRequest<AuthTokenPayload>(API_ENDPOINTS.AUTH_REGISTER, {
      method: 'POST',
      body: JSON.stringify(input),
    });
    setVolatileAccessToken(res.access_token);
    return res;
  },

  async login(input: {
    email?: string;
    username?: string;
    password: string;
    device_name?: string;
  }): Promise<AuthTokenPayload> {
    const res = await apiRequest<AuthTokenPayload>(API_ENDPOINTS.AUTH_LOGIN, {
      method: 'POST',
      body: JSON.stringify(input),
    });
    setVolatileAccessToken(res.access_token);
    return res;
  },

  async logout(): Promise<void> {
    try {
      if (!apiConfig.useMockData) {
        await apiRequest(API_ENDPOINTS.AUTH_LOGOUT, { method: 'POST' });
      }
    } finally {
      setVolatileAccessToken(null);
    }
  },

  async refresh(): Promise<AuthTokenPayload> {
    const res = await apiRequest<AuthTokenPayload>(API_ENDPOINTS.AUTH_REFRESH, {
      method: 'POST',
    });
    setVolatileAccessToken(res.access_token);
    return res;
  },

  async me(): Promise<AuthUser> {
    return apiRequest<AuthUser>(API_ENDPOINTS.AUTH_ME);
  },

  async verifyEmail(token: string): Promise<AuthUser> {
    return apiRequest<AuthUser>(API_ENDPOINTS.AUTH_VERIFY_EMAIL, {
      method: 'POST',
      body: JSON.stringify({ token }),
    });
  },

  async resendVerification(): Promise<{ status: string; dev_verification_token?: string | null }> {
    return apiRequest<{ status: string; dev_verification_token?: string | null }>(
      API_ENDPOINTS.AUTH_RESEND_VERIFICATION,
      { method: 'POST' },
    );
  },

  async listSessions(): Promise<{ items: AuthSessionRecord[]; active_count: number }> {
    return apiRequest<{ items: AuthSessionRecord[]; active_count: number }>(
      API_ENDPOINTS.AUTH_SESSIONS,
    );
  },

  async revokeSession(sessionId: string): Promise<{ revoked: boolean; session_id: string }> {
    return apiRequest<{ revoked: boolean; session_id: string }>(
      API_ENDPOINTS.AUTH_SESSION_REVOKE(sessionId),
      { method: 'DELETE' },
    );
  },

  async revokeOtherSessions(): Promise<{ revoked_count: number }> {
    return apiRequest<{ revoked_count: number }>(API_ENDPOINTS.AUTH_SESSIONS_OTHERS, {
      method: 'DELETE',
    });
  },

  async getProfile(): Promise<AuthUser> {
    return apiRequest<AuthUser>(API_ENDPOINTS.USERS_ME);
  },

  async updateProfile(input: {
    full_name?: string;
    email?: string;
    search_history_retention_days?: 0 | 7 | 30 | 90;
  }): Promise<{ user: AuthUser; dev_verification_token?: string | null }> {
    return apiRequest<{ user: AuthUser; dev_verification_token?: string | null }>(
      API_ENDPOINTS.USERS_ME,
      {
        method: 'PUT',
        body: JSON.stringify(input),
      },
    );
  },

  async changePassword(input: {
    current_password: string;
    new_password: string;
    confirm_new_password: string;
  }): Promise<AuthTokenPayload> {
    const res = await apiRequest<AuthTokenPayload>(API_ENDPOINTS.USERS_ME_PASSWORD, {
      method: 'PUT',
      body: JSON.stringify(input),
    });
    setVolatileAccessToken(res.access_token);
    return res;
  },

  async resetAssessmentData(
    input: ResetAssessmentDataInput,
  ): Promise<ResetAssessmentDataResult> {
    return apiRequest<ResetAssessmentDataResult>(API_ENDPOINTS.USERS_ME_RESET_DATA, {
      method: 'POST',
      body: JSON.stringify(input),
    });
  },

  async deleteAccount(input: {
    password: string;
    confirmation_text: string;
  }): Promise<{ deleted: boolean; message: string; retained_compliance_records: boolean }> {
    const res = await apiRequest<{
      deleted: boolean;
      message: string;
      retained_compliance_records: boolean;
    }>(API_ENDPOINTS.USERS_ME, {
      method: 'DELETE',
      body: JSON.stringify(input),
    });
    setVolatileAccessToken(null);
    return res;
  },
};
