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

const configuredBaseUrl = rawBaseUrl === '/' ? '' : rawBaseUrl.replace(/\/+$/, '');

export const apiConfig: ApiClientConfig = {
  baseUrl: configuredBaseUrl,
  useMockData: useMockEnv || (!rawBaseUrl && !useMockEnv),
  timeoutMs: 10000,
};

// Volatile in-memory JWT token (never persisted to localStorage/sessionStorage)
let volatileAccessToken: string | null = null;

export function setVolatileAccessToken(token: string | null): void {
  volatileAccessToken = token;
}

export function getVolatileAccessToken(): string | null {
  return volatileAccessToken;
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

  const controller = new AbortController();
  const timer = window.setTimeout(() => controller.abort(), apiConfig.timeoutMs);

  const headers = new Headers(options.headers ?? {});
  if (!(options.body instanceof FormData) && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json');
  }
  if (volatileAccessToken && !headers.has('Authorization')) {
    headers.set('Authorization', `Bearer ${volatileAccessToken}`);
  }

  try {
    const response = await fetch(`${apiConfig.baseUrl}${endpoint}`, {
      ...options,
      headers,
      signal: controller.signal,
    });

    if (!response.ok) {
      let detail = `Request failed with status ${response.status}`;
      try {
        const errBody = (await response.json()) as { message?: string };
        if (errBody?.message) detail = errBody.message;
      } catch {
        // ignore JSON parse failure on error body
      }
      throw new ApiClientError(detail, 'HTTP_ERROR', response.status);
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
