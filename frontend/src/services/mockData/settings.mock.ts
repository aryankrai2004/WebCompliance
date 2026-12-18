import type { AppSettings, SystemHealth } from '../../types/compliance';

export const DEFAULT_APP_SETTINGS: AppSettings = {
  organizationName: 'Northstar Compliance Assessment Team',
  auditorName: 'Elena Rostova',
  defaultFrameworkMode: 'both',
  localPrivacyModeEnabled: true,
  hostFirewallVerified: false,
  blockExternalTelemetry: true,
  disableExternalAi: true,
  redactSensitiveEvidence: true,
  allowedTargetDomains: [
    'portal.northstarclinic.org',
    'care.oakridgehealth.org',
    'intake.bayviewpediatrics.com',
  ],
  evidenceStoragePath: './local-data/evidence',
  reportStoragePath: './local-data/reports',
  databasePath: './local-data/database/webcompliance.sqlite',
  retentionDays: 90,
  autoPurgeExpiredScans: false,
};

export const INITIAL_SYSTEM_HEALTH: SystemHealth = {
  frontendMode: 'local-standalone',
  backendReachable: false,
  sqliteStatus: 'Pending local backend connection',
  playwrightStatus: 'Pending local backend connection',
  privacyGuaranteeNote:
    'Frontend runs with zero external trackers or CDN calls. Host-level firewall isolation is not verified from the browser.',
  lastCheckedAt: '2026-12-17 09:42',
};
