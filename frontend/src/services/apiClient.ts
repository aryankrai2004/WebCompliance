export class ApiClientError extends Error {
  public readonly statusCode?: number;
  public readonly code: string;

  constructor(message: string, code = 'API_ERROR', statusCode?: number) {
    super(message);
    this.name = 'ApiClientError';
    this.code = code;
    this.statusCode = statusCode;
  }
}

export interface ApiClientConfig {
  baseUrl: string;
  useMockData: boolean;
  timeoutMs: number;
}

const rawBaseUrl =
  typeof import.meta !== 'undefined' && import.meta.env?.VITE_API_BASE_URL
    ? String(import.meta.env.VITE_API_BASE_URL).trim()
    : '';
const useMockEnv =
  typeof import.meta !== 'undefined' &&
  String(import.meta.env?.VITE_USE_MOCK_DATA ?? '').toLowerCase() === 'true';

const trimmedBase = rawBaseUrl.replace(/\/+$/, '').replace(/\/api\/v1$/i, '');
const configuredBaseUrl = rawBaseUrl === '/' ? '' : trimmedBase;

export const apiConfig: ApiClientConfig = {
  baseUrl: configuredBaseUrl,
  useMockData: useMockEnv || (!rawBaseUrl && !useMockEnv),
  timeoutMs: 10000,
};

// Volatile in-memory JWT token (never persisted to localStorage/sessionStorage)
let volatileAccessToken: string | null = null;
let sessionExpiredHandler: (() => void) | null = null;
let inflightRefresh: Promise<boolean> | null = null;

export function setVolatileAccessToken(token: string | null): void {
  volatileAccessToken = token;
}

export function getVolatileAccessToken(): string | null {
  return volatileAccessToken;
}

export function registerSessionExpiredHandler(handler: (() => void) | null): void {
  sessionExpiredHandler = handler;
}

export function getCsrfTokenFromCookie(): string | null {
  if (typeof document === 'undefined') return null;
  const cookies = document.cookie ? document.cookie.split(';') : [];
  for (const part of cookies) {
    const trimmed = part.trim();
    if (trimmed.startsWith('wc_csrf_token=')) {
      return decodeURIComponent(trimmed.slice('wc_csrf_token='.length));
    }
  }
  return null;
}

async function tryRefreshSession(): Promise<boolean> {
  if (inflightRefresh) {
    return inflightRefresh;
  }
  inflightRefresh = (async () => {
    try {
      const headers = new Headers({ 'Content-Type': 'application/json' });
      const csrf = getCsrfTokenFromCookie();
      if (csrf) {
        headers.set('X-CSRF-Token', csrf);
      }
      const res = await fetch(`${apiConfig.baseUrl}/api/v1/auth/refresh`, {
        method: 'POST',
        credentials: 'include',
        headers,
      });
      if (!res.ok) {
        setVolatileAccessToken(null);
        return false;
      }
      const body = (await res.json()) as { access_token?: string };
      if (body?.access_token) {
        setVolatileAccessToken(body.access_token);
      }
      return true;
    } catch {
      setVolatileAccessToken(null);
      return false;
    } finally {
      inflightRefresh = null;
    }
  })();
  return inflightRefresh;
}

const _NO_REFRESH_ENDPOINTS = new Set([
  '/api/v1/auth/login',
  '/api/v1/auth/register',
  '/api/v1/auth/refresh',
  '/api/v1/auth/logout',
]);

async function executeFetch<T>(
  endpoint: string,
  options: RequestInit,
  allowRefreshRetry: boolean,
): Promise<T> {
  const controller = new AbortController();
  const timer = window.setTimeout(() => controller.abort(), apiConfig.timeoutMs);

  const method = (options.method ?? 'GET').toUpperCase();
  const headers = new Headers(options.headers ?? {});
  if (!(options.body instanceof FormData) && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json');
  }
  if (volatileAccessToken && !headers.has('Authorization')) {
    headers.set('Authorization', `Bearer ${volatileAccessToken}`);
  }
  if (['POST', 'PUT', 'PATCH', 'DELETE'].includes(method)) {
    const csrf = getCsrfTokenFromCookie();
    if (csrf && !headers.has('X-CSRF-Token')) {
      headers.set('X-CSRF-Token', csrf);
    }
  }

  try {
    const response = await fetch(`${apiConfig.baseUrl}${endpoint}`, {
      ...options,
      method,
      credentials: 'include',
      headers,
      signal: controller.signal,
    });

    if (response.status === 401 && allowRefreshRetry && !_NO_REFRESH_ENDPOINTS.has(endpoint)) {
      window.clearTimeout(timer);
      const refreshed = await tryRefreshSession();
      if (refreshed) {
        return executeFetch<T>(endpoint, options, false);
      }
      sessionExpiredHandler?.();
    }

    if (!response.ok) {
      let detail = `Request failed with status ${response.status}`;
      let code = 'HTTP_ERROR';
      try {
        const errBody = (await response.json()) as { message?: string; code?: string };
        if (errBody?.message) detail = errBody.message;
        if (errBody?.code) code = errBody.code;
      } catch {
        // ignore JSON parse failure on error body
      }
      throw new ApiClientError(detail, code, response.status);
    }

    if (response.status === 204) {
      return undefined as T;
    }
    return (await response.json()) as T;
  } catch (err) {
    if (err instanceof ApiClientError) {
      throw err;
    }
    if (err instanceof DOMException && err.name === 'AbortError') {
      throw new ApiClientError('Request timed out.', 'TIMEOUT');
    }
    throw new ApiClientError(
      'Unable to reach local compliance backend service.',
      'NETWORK_ERROR',
    );
  } finally {
    window.clearTimeout(timer);
  }
}

export async function apiRequest<T>(
  endpoint: string,
  options: RequestInit = {},
): Promise<T> {
  if (apiConfig.useMockData) {
    throw new ApiClientError(
      'Backend API base URL is not configured; running in local standalone mode.',
      'BACKEND_UNCONFIGURED',
    );
  }
  return executeFetch<T>(endpoint, options, true);
}

export async function apiDownloadFile(endpoint: string, fallbackFilename: string): Promise<void> {
  if (apiConfig.useMockData) {
    throw new ApiClientError('Backend API is disabled in standalone mode.', 'BACKEND_UNCONFIGURED');
  }
  const headers = new Headers();
  if (volatileAccessToken) {
    headers.set('Authorization', `Bearer ${volatileAccessToken}`);
  }
  let response = await fetch(`${apiConfig.baseUrl}${endpoint}`, {
    method: 'GET',
    credentials: 'include',
    headers,
  });
  if (response.status === 401) {
    const refreshed = await tryRefreshSession();
    if (refreshed) {
      const retryHeaders = new Headers();
      if (volatileAccessToken) {
        retryHeaders.set('Authorization', `Bearer ${volatileAccessToken}`);
      }
      response = await fetch(`${apiConfig.baseUrl}${endpoint}`, {
        method: 'GET',
        credentials: 'include',
        headers: retryHeaders,
      });
    } else {
      sessionExpiredHandler?.();
    }
  }
  if (!response.ok) {
    throw new ApiClientError(`Download failed (${response.status})`, 'DOWNLOAD_FAILED', response.status);
  }
  const blob = await response.blob();
  const disp = response.headers.get('content-disposition') ?? '';
  const match = disp.match(/filename="?([^"]+)"?/i);
  const filename = match?.[1] || fallbackFilename;
  const objectUrl = URL.createObjectURL(blob);
  const anchor = document.createElement('a');
  anchor.href = objectUrl;
  anchor.download = filename;
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  URL.revokeObjectURL(objectUrl);
}
