import React, { useEffect, useState } from 'react';
import { CheckCircle2, Plus, RotateCcw, Save, Server, ShieldAlert, Trash2 } from 'lucide-react';
import { useAppState } from '../../context/AppStateContext';
import { useDocumentTitle } from '../../hooks/useDocumentTitle';
import { searchHistoryService } from '../../services/searchHistoryService';
import type { AppSettings, ResetAssessmentDataInput, ResetAssessmentDataResult } from '../../types/compliance';
import { ConfirmationDialog } from '../../components/common/ConfirmationDialog';
import { FormInput } from '../../components/common/FormInput';
import { FormSelect } from '../../components/common/FormSelect';
import { LoadingState } from '../../components/common/LoadingState';
import { PageHeader } from '../../components/common/PageHeader';
import { ToggleSwitch } from '../../components/common/ToggleSwitch';

const DEFAULT_RESET_SCOPE: Omit<ResetAssessmentDataInput, 'confirmText'> = {
  includeProjects: true,
  includeScans: true,
  includeReports: true,
  includeAlerts: true,
  includeNotifications: true,
  includeSchedules: true,
  includeManualEvidence: true,
  includeDsar: true,
  includeApplicability: true,
  includeSearchHistory: false,
};

export const SettingsPage: React.FC = () => {
  useDocumentTitle('Settings & Privacy');
  const { settings, systemHealth, saveSettings, resetAssessmentData } = useAppState();

  const [draft, setDraft] = useState<AppSettings | null>(settings);
  const [newDomain, setNewDomain] = useState('');
  const [domainError, setDomainError] = useState<string | null>(null);
  const [savedBanner, setSavedBanner] = useState(false);

  const [resetScope, setResetScope] = useState(DEFAULT_RESET_SCOPE);
  const [confirmResetOpen, setConfirmResetOpen] = useState(false);
  const [confirmText, setConfirmText] = useState('');
  const [resetBusy, setResetBusy] = useState(false);
  const [resetResult, setResetResult] = useState<ResetAssessmentDataResult | null>(null);
  const [resetError, setResetError] = useState<string | null>(null);

  const [confirmSearchClearOpen, setConfirmSearchClearOpen] = useState(false);
  const [searchClearMessage, setSearchClearMessage] = useState<string | null>(null);

  const settingsKey = settings ? JSON.stringify(settings) : '';
  useEffect(() => {
    if (settings) {
      setDraft(structuredClone(settings));
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [settingsKey]);

  if (!draft) {
    return <LoadingState />;
  }

  const handleAddDomain = () => {
    const cleaned = newDomain.trim().toLowerCase();
    if (!cleaned || !cleaned.includes('.')) {
      setDomainError('Enter a valid hostname such as portal.example.org');
      return;
    }
    if (draft.allowedTargetDomains.includes(cleaned)) {
      setDomainError('Domain is already in the allowlist.');
      return;
    }
    setDomainError(null);
    setDraft((prev) =>
      prev
        ? { ...prev, allowedTargetDomains: [...prev.allowedTargetDomains, cleaned] }
        : prev,
    );
    setNewDomain('');
  };

  const handleRemoveDomain = (domain: string) => {
    setDraft((prev) =>
      prev
        ? {
            ...prev,
            allowedTargetDomains: prev.allowedTargetDomains.filter((d) => d !== domain),
          }
        : prev,
    );
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    await saveSettings(draft);
    setSavedBanner(true);
    window.setTimeout(() => setSavedBanner(false), 3500);
  };

  return (
    <div className="flex flex-col gap-gutter-lg">
      <PageHeader
        title="Settings & Privacy"
        subtitle="Configure local storage paths, privacy isolation controls, domain allowlists, and retention policies."
      />

      {savedBanner ? (
        <div
          role="status"
          className="px-gutter-md py-gutter-sm rounded bg-success-container text-on-success-container flex items-center gap-gutter-sm font-body text-body-md"
        >
          <CheckCircle2 className="w-4 h-4 shrink-0" aria-hidden="true" />
          <span>Settings saved and persisted to local SQLite database.</span>
        </div>
      ) : null}

      <form
        onSubmit={(e) => void handleSubmit(e)}
        className="grid grid-cols-1 xl:grid-cols-3 gap-gutter-lg items-start"
      >
        <div className="xl:col-span-2 flex flex-col gap-gutter-lg">
          {/* General Settings */}
          <section className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-gutter-lg flex flex-col gap-gutter-md">
            <h2 className="font-headline text-headline-md text-light-on-surface border-b border-border-subtle pb-gutter-sm">
              General Workspace Settings
            </h2>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-gutter-md">
              <FormInput
                label="Organization / Team Name"
                value={draft.organizationName}
                onChange={(e) =>
                  setDraft({ ...draft, organizationName: e.target.value })
                }
              />
              <FormInput
                label="Lead Auditor Name"
                value={draft.auditorName}
                onChange={(e) => setDraft({ ...draft, auditorName: e.target.value })}
              />
            </div>
            <div className="sm:w-72">
              <FormSelect
                label="Default Assessment Framework"
                value={draft.defaultFrameworkMode}
                onChange={(e) =>
                  setDraft({
                    ...draft,
                    defaultFrameworkMode: e.target.value as AppSettings['defaultFrameworkMode'],
                  })
                }
                options={[
                  { value: 'both', label: 'Both HIPAA & GDPR' },
                  { value: 'hipaa', label: 'HIPAA Only' },
                  { value: 'gdpr', label: 'GDPR Only' },
                ]}
              />
            </div>
          </section>

          {/* Privacy Mode & Network Controls */}
          <section className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-gutter-lg flex flex-col gap-gutter-sm">
            <h2 className="font-headline text-headline-md text-light-on-surface border-b border-border-subtle pb-gutter-sm">
              Privacy Mode &amp; Outbound Network Controls
            </h2>

            <div className="p-gutter-sm rounded bg-light-secondary-container/50 border border-light-secondary/20 flex items-start gap-gutter-sm mb-gutter-xs">
              <ShieldAlert className="w-4 h-4 text-light-secondary shrink-0 mt-0.5" aria-hidden="true" />
              <p className="font-body text-body-sm text-light-on-secondary-container">
                Frontend controls prevent client telemetry and third-party API calls. Strict
                outbound network isolation must also be enforced via host-level firewall or
                network namespace rules when conducting air-gapped audits.
              </p>
            </div>

            <div className="divide-y divide-border-subtle">
              <ToggleSwitch
                label="Local Privacy Mode (App-Level)"
                description="Restricts all processing and exports to local workspace storage."
                checked={draft.localPrivacyModeEnabled}
                onChange={(checked) =>
                  setDraft({ ...draft, localPrivacyModeEnabled: checked })
                }
              />
              <ToggleSwitch
                label="Disable External AI APIs"
                description="Prevents sending findings or HTML snippets to external LLM providers."
                checked={draft.disableExternalAi}
                onChange={(checked) => setDraft({ ...draft, disableExternalAi: checked })}
              />
              <ToggleSwitch
                label="Block Outbound Telemetry"
                description="Disables analytics, crash reporting, and external CDN requests."
                checked={draft.blockExternalTelemetry}
                onChange={(checked) =>
                  setDraft({ ...draft, blockExternalTelemetry: checked })
                }
              />
              <ToggleSwitch
                label="Sensitive-Data Evidence Redaction"
                description="Masks tokens, cookies, and suspected patient identifiers in stored evidence."
                checked={draft.redactSensitiveEvidence}
                onChange={(checked) =>
                  setDraft({ ...draft, redactSensitiveEvidence: checked })
                }
              />
              <ToggleSwitch
                label="Host Firewall Isolation Attested by Operator"
                description="Enable only after verifying OS/host firewall blocks unauthorized outbound connections."
                checked={draft.hostFirewallVerified}
                onChange={(checked) =>
                  setDraft({ ...draft, hostFirewallVerified: checked })
                }
              />
            </div>
          </section>

          {/* Local Storage & Retention */}
          <section className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-gutter-lg flex flex-col gap-gutter-md">
            <h2 className="font-headline text-headline-md text-light-on-surface border-b border-border-subtle pb-gutter-sm">
              Local Storage &amp; Data Retention
            </h2>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-gutter-md">
              <FormInput
                label="Evidence Storage Directory"
                mono
                value={draft.evidenceStoragePath}
                onChange={(e) =>
                  setDraft({ ...draft, evidenceStoragePath: e.target.value })
                }
              />
              <FormInput
                label="Reports Storage Directory"
                mono
                value={draft.reportStoragePath}
                onChange={(e) =>
                  setDraft({ ...draft, reportStoragePath: e.target.value })
                }
              />
              <FormInput
                label="SQLite Database Path"
                mono
                value={draft.databasePath}
                onChange={(e) => setDraft({ ...draft, databasePath: e.target.value })}
              />
              <FormInput
                label="Retention Window (Days)"
                type="number"
                min={7}
                max={3650}
                mono
                value={draft.retentionDays}
                onChange={(e) =>
                  setDraft({
                    ...draft,
                    retentionDays: Math.max(7, Number(e.target.value) || 7),
                  })
                }
              />
            </div>
            <ToggleSwitch
              label="Automatically purge expired scan artifacts"
              description="Delete local scan evidence older than the configured retention period."
              checked={draft.autoPurgeExpiredScans}
              onChange={(checked) =>
                setDraft({ ...draft, autoPurgeExpiredScans: checked })
              }
            />
          </section>

          {/* Allowed Target Domains */}
          <section className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-gutter-lg flex flex-col gap-gutter-md">
            <h2 className="font-headline text-headline-md text-light-on-surface border-b border-border-subtle pb-gutter-sm">
              Authorized Domain Allowlist
            </h2>
            <div className="flex flex-col sm:flex-row sm:items-end gap-gutter-sm">
              <div className="flex-1">
                <FormInput
                  label="Add Authorized Domain"
                  mono
                  value={newDomain}
                  placeholder="portal.example.org"
                  error={domainError ?? undefined}
                  onChange={(e) => {
                    setDomainError(null);
                    setNewDomain(e.target.value);
                  }}
                />
              </div>
              <button
                type="button"
                onClick={handleAddDomain}
                className="inline-flex items-center justify-center gap-1.5 px-gutter-md py-gutter-sm rounded border border-light-outline-variant bg-light-surface-container-lowest font-body text-label-lg text-light-on-surface hover:bg-light-surface-container shrink-0"
              >
                <Plus className="w-4 h-4" aria-hidden="true" />
                <span>Add Domain</span>
              </button>
            </div>
            <ul className="flex flex-col gap-gutter-xs">
              {draft.allowedTargetDomains.map((domain) => (
                <li
                  key={domain}
                  className="flex items-center justify-between px-gutter-md py-gutter-sm rounded bg-light-surface-container-low border border-border-subtle"
                >
                  <span className="font-mono text-mono-sm text-light-on-surface">
                    {domain}
                  </span>
                  <button
                    type="button"
                    onClick={() => handleRemoveDomain(domain)}
                    aria-label={`Remove ${domain}`}
                    className="p-1 text-light-on-surface-variant hover:text-light-error"
                  >
                    <Trash2 className="w-4 h-4" aria-hidden="true" />
                  </button>
                </li>
              ))}
            </ul>
          </section>
        </div>

        {/* Right Column: System Health & Save */}
        <aside className="xl:col-span-1 flex flex-col gap-gutter-lg xl:sticky xl:top-24">
          <section className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-gutter-lg flex flex-col gap-gutter-md">
            <div className="flex items-center gap-gutter-sm border-b border-border-subtle pb-gutter-sm">
              <Server className="w-5 h-5 text-light-tertiary" aria-hidden="true" />
              <h2 className="font-headline text-headline-md text-light-on-surface">
                System Health &amp; Isolation
              </h2>
            </div>

            <dl className="flex flex-col gap-gutter-sm font-body text-body-sm">
              <div className="flex justify-between gap-2 py-1 border-b border-border-subtle">
                <dt className="text-light-on-surface-variant">Frontend Mode</dt>
                <dd className="font-mono text-light-on-surface font-bold">
                  {systemHealth?.frontendMode ?? 'local-standalone'}
                </dd>
              </div>
              <div className="flex justify-between gap-2 py-1 border-b border-border-subtle">
                <dt className="text-light-on-surface-variant">Backend API</dt>
                <dd className="font-mono text-warning font-bold">
                  {systemHealth?.backendReachable ? 'Connected' : 'Standalone UI'}
                </dd>
              </div>
              <div className="flex justify-between gap-2 py-1 border-b border-border-subtle">
                <dt className="text-light-on-surface-variant">SQLite Storage</dt>
                <dd className="font-mono text-light-on-surface-variant text-right">
                  {systemHealth?.sqliteStatus}
                </dd>
              </div>
              <div className="flex justify-between gap-2 py-1 border-b border-border-subtle">
                <dt className="text-light-on-surface-variant">Playwright Engine</dt>
                <dd className="font-mono text-light-on-surface-variant text-right">
                  {systemHealth?.playwrightStatus}
                </dd>
              </div>
            </dl>

            <p className="font-body text-body-sm text-light-on-surface-variant bg-light-surface-container-low p-gutter-sm rounded border border-border-subtle">
              {systemHealth?.privacyGuaranteeNote}
            </p>

            <button
              type="submit"
              className="w-full inline-flex items-center justify-center gap-gutter-sm px-gutter-md py-gutter-sm bg-light-primary text-light-on-primary rounded font-body text-label-lg hover:bg-light-primary-container transition-colors duration-state-change"
            >
              <Save className="w-4 h-4" aria-hidden="true" />
              <span>Save Configuration</span>
            </button>
          </section>
        </aside>
      </form>

      {/* Fresh Start & Assessment Data Reset */}
      <section className="bg-light-surface-container-lowest border border-light-error/30 rounded-md p-gutter-lg flex flex-col gap-gutter-md">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-gutter-sm border-b border-border-subtle pb-gutter-sm">
          <div>
            <h2 className="font-headline text-headline-md text-light-on-surface">
              Reset My Assessment Data &amp; Fresh Start
            </h2>
            <p className="font-body text-body-sm text-light-on-surface-variant">
              Clear selected or all workspace assessment records strictly for your signed-in account. Your login credentials remain intact.
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-gutter-sm shrink-0">
            <button
              type="button"
              onClick={() => setConfirmSearchClearOpen(true)}
              className="inline-flex items-center gap-1.5 px-gutter-md py-gutter-sm rounded border border-light-outline-variant bg-light-surface-container-lowest font-body text-label-md text-light-on-surface hover:bg-light-surface-container"
            >
              <Trash2 className="w-4 h-4 text-light-error" aria-hidden="true" />
              <span>Clear Search History</span>
            </button>
            <button
              type="button"
              onClick={() => {
                setConfirmText('');
                setResetError(null);
                setConfirmResetOpen(true);
              }}
              className="inline-flex items-center gap-1.5 px-gutter-md py-gutter-sm rounded bg-light-error text-light-on-error font-body text-label-lg hover:bg-light-error/90"
            >
              <RotateCcw className="w-4 h-4" aria-hidden="true" />
              <span>Reset All My Assessment Data</span>
            </button>
          </div>
        </div>

        {resetResult ? (
          <div
            role="status"
            className="px-gutter-md py-gutter-sm rounded bg-success-container text-on-success-container font-body text-body-sm"
          >
            <strong>{resetResult.message}</strong> Removed {resetResult.projectsDeleted} project(s),{' '}
            {resetResult.scansDeleted} scan(s), {resetResult.findingsDeleted} finding(s),{' '}
            {resetResult.evidenceDeleted} evidence item(s), {resetResult.reportsDeleted} report(s),{' '}
            {resetResult.alertsDeleted} alert(s), and {resetResult.filesRemoved} local file(s).
          </div>
        ) : null}

        {searchClearMessage ? (
          <div
            role="status"
            className="px-gutter-md py-gutter-sm rounded bg-success-container text-on-success-container font-body text-body-sm"
          >
            {searchClearMessage}
          </div>
        ) : null}

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-gutter-sm">
          {(
            [
              ['includeProjects', 'Projects & Authorized Scopes'],
              ['includeScans', 'Scan History, Findings & Evidence'],
              ['includeReports', 'Generated Reports (PDF/XLSX/JSON/CSV)'],
              ['includeAlerts', 'Security & Compliance Alerts'],
              ['includeNotifications', 'Notifications Feed'],
              ['includeSchedules', 'Recurring Scan Schedules'],
              ['includeManualEvidence', 'Manual Governance Evidence'],
              ['includeDsar', 'DSAR Tracking Records'],
              ['includeApplicability', 'Regulatory Applicability Records'],
              ['includeSearchHistory', 'Saved Search History'],
            ] as const
          ).map(([key, label]) => (
            <label
              key={key}
              className="flex items-center gap-2 p-gutter-sm rounded bg-light-surface-container-low border border-border-subtle font-body text-body-sm text-light-on-surface cursor-pointer"
            >
              <input
                type="checkbox"
                checked={resetScope[key]}
                onChange={(e) =>
                  setResetScope((prev) => ({ ...prev, [key]: e.target.checked }))
                }
              />
              <span>{label}</span>
            </label>
          ))}
        </div>
      </section>

      <ConfirmationDialog
        open={confirmResetOpen}
        title="Confirm Assessment Data Reset"
        description="This permanently deletes the selected assessment records and local evidence/report files owned strictly by your account. Active scans for your account will be stopped cleanly."
        confirmLabel={resetBusy ? 'Resetting...' : 'Confirm Reset'}
        tone="danger"
        onCancel={() => {
          setConfirmResetOpen(false);
          setResetError(null);
        }}
        onConfirm={() => {
          const isFullReset =
            resetScope.includeProjects &&
            resetScope.includeScans &&
            resetScope.includeReports &&
            resetScope.includeAlerts;
          if (isFullReset && confirmText.trim().toUpperCase() !== 'RESET') {
            setResetError('Type RESET in all caps to confirm full assessment data reset.');
            return;
          }
          setResetBusy(true);
          setResetError(null);
          void resetAssessmentData({ ...resetScope, confirmText })
            .then((res) => {
              setResetResult(res);
              setConfirmResetOpen(false);
            })
            .catch((err) => {
              setResetError(err instanceof Error ? err.message : 'Failed to reset assessment data.');
            })
            .finally(() => setResetBusy(false));
        }}
      >
        <div className="flex flex-col gap-gutter-sm">
          {resetScope.includeProjects &&
          resetScope.includeScans &&
          resetScope.includeReports &&
          resetScope.includeAlerts ? (
            <label className="flex flex-col gap-1 font-body text-label-md text-light-on-surface">
              <span>Type RESET to confirm full data reset</span>
              <input
                type="text"
                value={confirmText}
                onChange={(e) => setConfirmText(e.target.value)}
                placeholder="RESET"
                className="px-gutter-sm py-gutter-xs rounded border border-light-outline-variant bg-light-surface-container-lowest font-mono text-mono-sm"
              />
            </label>
          ) : null}
          {resetError ? (
            <p className="font-body text-body-sm text-light-error" role="alert">
              {resetError}
            </p>
          ) : null}
        </div>
      </ConfirmationDialog>

      <ConfirmationDialog
        open={confirmSearchClearOpen}
        title="Clear Search History"
        description="Permanently remove all saved search history entries belonging to your account?"
        confirmLabel="Clear Search History"
        tone="danger"
        onCancel={() => setConfirmSearchClearOpen(false)}
        onConfirm={() => {
          void searchHistoryService.clearHistory().then((res) => {
            setSearchClearMessage(res.message);
            setConfirmSearchClearOpen(false);
          });
        }}
      />
    </div>
  );
};
