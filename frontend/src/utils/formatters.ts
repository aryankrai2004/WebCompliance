export function formatNumber(value: number): string {
  return new Intl.NumberFormat('en-US').format(value);
}

export function formatDuration(seconds: number): string {
  if (seconds < 60) {
    return `${seconds}s`;
  }
  const mins = Math.floor(seconds / 60);
  const secs = seconds % 60;
  return `${mins}m ${secs.toString().padStart(2, '0')}s`;
}

export function formatIsoTimestamp(date: Date = new Date()): string {
  const pad = (n: number) => n.toString().padStart(2, '0');
  const year = date.getFullYear();
  const month = pad(date.getMonth() + 1);
  const day = pad(date.getDate());
  const hours = pad(date.getHours());
  const mins = pad(date.getMinutes());
  return `${year}-${month}-${day} ${hours}:${mins}`;
}

export interface ParsedUrlValidation {
  valid: boolean;
  hostname: string;
  protocol: string;
  isHttps: boolean;
  errorMessage?: string;
}

export function validateTargetUrl(rawUrl: string): ParsedUrlValidation {
  const trimmed = rawUrl.trim();
  if (!trimmed) {
    return {
      valid: false,
      hostname: '',
      protocol: '',
      isHttps: false,
      errorMessage: 'Target website URL is required.',
    };
  }
  try {
    const parsed = new URL(trimmed);
    if (parsed.protocol !== 'https:' && parsed.protocol !== 'http:') {
      return {
        valid: false,
        hostname: parsed.hostname,
        protocol: parsed.protocol,
        isHttps: false,
        errorMessage: 'Only http:// or https:// URLs are supported.',
      };
    }
    if (!parsed.hostname || !parsed.hostname.includes('.')) {
      return {
        valid: false,
        hostname: parsed.hostname,
        protocol: parsed.protocol,
        isHttps: parsed.protocol === 'https:',
        errorMessage: 'Enter a valid fully qualified domain name (e.g., https://portal.example.org).',
      };
    }
    return {
      valid: true,
      hostname: parsed.hostname,
      protocol: parsed.protocol,
      isHttps: parsed.protocol === 'https:',
    };
  } catch {
    return {
      valid: false,
      hostname: '',
      protocol: '',
      isHttps: false,
      errorMessage: 'Invalid URL format. Include protocol such as https://',
    };
  }
}
