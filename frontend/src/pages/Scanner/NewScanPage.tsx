import React, { useState } from 'react';
import {
  AlertTriangle,
  Check,
  CheckCircle2,
  CloudOff,
  EyeOff,
  Gavel,
  Globe,
  HardDrive,
  Laptop,
  Lock,
  Network,
  Play,
  Save,
  ShieldCheck,
  ShieldAlert,
  DatabaseBackup,
} from 'lucide-react';
import { Link, useNavigate } from 'react-router-dom';
import { ROUTES } from '../../constants/routes';
import { useAppState } from '../../context/AppStateContext';
import { useDocumentTitle } from '../../hooks/useDocumentTitle';
import { scanService } from '../../services/scanService';
import { validateTargetUrl } from '../../utils/formatters';
import { ConfirmationDialog } from '../../components/common/ConfirmationDialog';
import { FormInput } from '../../components/common/FormInput';
import { PageHeader } from '../../components/common/PageHeader';

export const NewScanPage: React.FC = () => {
  useDocumentTitle('New Website Assessment');
  const navigate = useNavigate();
  const { scanConfig, setScanConfig, startScanExecution, settings, projects, applicabilityRecords } =
    useAppState();

  const [urlError, setUrlError] = useState<string | null>(null);
  const [authError, setAuthError] = useState<string | null>(null);
  const [validationMessage, setValidationMessage] = useState<string | null>(null);
  const [savedNotice, setSavedNotice] = useState<string | null>(null);
  const [confirmOpen, setConfirmOpen] = useState(false);

  const parsedUrl = validateTargetUrl(scanConfig.targetUrl);
  const domainDisplay = parsedUrl.valid ? parsedUrl.hostname : 'Invalid URL';

  const handleValidateUrl = async () => {
    setSavedNotice(null);
    const result = await scanService.validateTargetWebsite(scanConfig.targetUrl);
    if (!result.valid) {
      setUrlError(result.message);
      setValidationMessage(null);
      setScanConfig((prev) => ({
        ...prev,
        urlValidated: false,
        urlReachable: false,
        httpsEnabled: false,
        tlsSummary: result.tlsSummary,
      }));
      return;
    }

    setUrlError(null);
    setValidationMessage(result.message);
    setScanConfig((prev) => ({
      ...prev,
      urlValidated: true,
      urlReachable: result.reachable,
      httpsEnabled: result.httpsEnabled,
      tlsSummary: result.tlsSummary,
      authorizedTargetDomains:
        prev.authorizedTargetDomains.trim() || result.domain,
    }));
  };

  const handleStartRequest = (e: React.FormEvent) => {
    e.preventDefault();
    setSavedNotice(null);

    const check = validateTargetUrl(scanConfig.targetUrl);
    if (!check.valid) {
      setUrlError(check.errorMessage ?? 'Please enter a valid target URL.');
      return;
    }
    setUrlError(null);

    if (!scanConfig.authorizationConfirmed) {
      setAuthError(
        'You must confirm explicit authorization to assess the target website before starting.',
      );
      return;
    }
    setAuthError(null);
    setConfirmOpen(true);
  };

  const handleConfirmStart = async () => {
    setConfirmOpen(false);
    try {
      await startScanExecution(scanConfig);
      navigate(ROUTES.SCAN_EXECUTION);
    } catch (err) {
      setUrlError(
        err instanceof Error ? err.message : 'Unable to start scan with backend policy.',
      );
    }
  };

  const handleSaveConfig = () => {
    setSavedNotice(
      'Scan configuration retained in local workspace session. Navigate freely without losing settings.',
    );
  };

  return (
    <div className="flex flex-col gap-gutter-lg">
      <PageHeader
        title="New Website Assessment"
        subtitle="Evaluate an authorized website against HIPAA and GDPR requirements."
      />

      {savedNotice ? (
        <div
          role="status"
          className="px-gutter-md py-gutter-sm rounded bg-success-container text-on-success-container flex items-center gap-gutter-sm font-body text-body-md"
        >
          <CheckCircle2 className="w-4 h-4 shrink-0" aria-hidden="true" />
          <span>{savedNotice}</span>
        </div>
      ) : null}

      <form
        onSubmit={handleStartRequest}
        className="grid grid-cols-1 xl:grid-cols-3 gap-gutter-lg items-start"
      >
        {/* Left 2 Columns: Sections A - D */}
        <div className="xl:col-span-2 flex flex-col gap-gutter-lg">
          {/* SECTION A — TARGET WEBSITE */}
          <section className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-gutter-lg flex flex-col gap-gutter-md">
            <header className="border-b border-border-subtle pb-gutter-sm flex flex-wrap items-center justify-between gap-gutter-sm">
              <div>
                <h2 className="font-headline text-headline-md text-light-on-surface">
                  Section A — Target Website &amp; Project Scope
                </h2>
                <p className="font-body text-body-sm text-light-on-surface-variant">
                  Select an authorized project or enter a target URL and verify HTTPS transport configuration.
                </p>
              </div>
              <Link
                to={ROUTES.APPLICABILITY}
                className="font-body text-label-md text-light-secondary hover:underline"
              >
                Applicability Questionnaire ({applicabilityRecords.length})
              </Link>
            </header>

            {projects.length > 0 ? (
              <label className="flex flex-col gap-gutter-xs">
                <span className="font-body text-label-md text-light-on-surface">
                  Link to Authorized Project (Optional)
                </span>
                <select
                  value={scanConfig.projectId ?? ''}
                  onChange={(e) => {
                    const pid = e.target.value || undefined;
                    const proj = projects.find((p) => p.id === pid);
                    setScanConfig((prev) => ({
                      ...prev,
                      projectId: pid,
                      targetUrl: proj ? proj.target_url : prev.targetUrl,
                      authorizedTargetDomains: proj
                        ? proj.scope.authorized_domains.join(', ')
                        : prev.authorizedTargetDomains,
                    }));
                  }}
                  className="px-gutter-md py-gutter-sm rounded border border-light-outline-variant bg-light-surface-container-lowest font-body text-body-md text-light-on-surface"
                >
                  <option value="">Standalone Assessment (Ad-hoc Target URL)</option>
                  {projects.map((p) => (
                    <option key={p.id} value={p.id}>
                      {p.name} ({p.target_url})
                    </option>
                  ))}
                </select>
              </label>
            ) : null}

            <div className="flex flex-col sm:flex-row sm:items-end gap-gutter-sm">
              <div className="flex-1">
                <FormInput
                  label="Website URL"
                  type="url"
                  mono
                  value={scanConfig.targetUrl}
                  placeholder="https://example.org"
                  error={urlError ?? undefined}
                  icon={<Globe className="w-4 h-4" />}
                  onChange={(e) => {
                    setUrlError(null);
                    setValidationMessage(null);
                    setScanConfig((prev) => ({
                      ...prev,
                      targetUrl: e.target.value,
                      urlValidated: false,
                    }));
                  }}
                />
              </div>
              <button
                type="button"
                onClick={() => void handleValidateUrl()}
                className="inline-flex items-center justify-center gap-gutter-sm px-gutter-md py-gutter-sm bg-light-surface-container-lowest text-light-on-surface border border-light-outline-variant rounded font-body text-label-lg hover:bg-light-surface-container transition-colors duration-state-change shrink-0"
              >
                <CheckCircle2 className="w-4 h-4 text-light-secondary" aria-hidden="true" />
                <span>Validate URL</span>
              </button>
            </div>

            {validationMessage ? (
              <div className="px-gutter-sm py-gutter-xs rounded bg-light-secondary-container/60 text-light-on-secondary-container font-body text-body-sm">
                {validationMessage}
              </div>
            ) : null}

            <div className="grid grid-cols-1 sm:grid-cols-3 gap-gutter-md p-gutter-md rounded bg-light-surface-container-low border border-border-subtle">
              <div className="flex flex-col gap-gutter-xs">
                <span className="font-body text-label-sm text-light-on-surface-variant">
                  Domain Information
                </span>
                <span className="font-mono text-mono-md text-light-on-surface truncate">
                  {domainDisplay}
                </span>
              </div>
              <div className="flex flex-col gap-gutter-xs">
                <span className="font-body text-label-sm text-light-on-surface-variant">
                  URL Validation State
                </span>
                <span
                  className={`inline-flex items-center gap-1 font-body text-body-md font-bold ${
                    parsedUrl.valid ? 'text-success' : 'text-light-error'
                  }`}
                >
                  <CheckCircle2 className="w-4 h-4" aria-hidden="true" />
                  <span>{parsedUrl.valid ? 'Syntax Valid' : 'Check URL'}</span>
                </span>
              </div>
              <div className="flex flex-col gap-gutter-xs">
                <span className="font-body text-label-sm text-light-on-surface-variant">
                  HTTPS Indicator
                </span>
                <span
                  className={`inline-flex items-center gap-1 font-body text-body-md font-bold ${
                    parsedUrl.isHttps ? 'text-light-secondary' : 'text-warning'
                  }`}
                >
                  <Lock className="w-4 h-4" aria-hidden="true" />
                  <span>
                    {parsedUrl.valid
                      ? parsedUrl.isHttps
                        ? 'HTTPS Scheme'
                        : 'HTTP (Unencrypted)'
                      : 'Unknown'}
                  </span>
                </span>
              </div>
            </div>
          </section>

          {/* SECTION B — AUTHORIZATION AND SCOPE */}
          <section className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-gutter-lg flex flex-col gap-gutter-md">
            <header className="border-b border-border-subtle pb-gutter-sm">
              <h2 className="font-headline text-headline-md text-light-on-surface">
                Section B — Authorization and Scope
              </h2>
              <p className="font-body text-body-sm text-light-on-surface-variant">
                Define crawl boundaries and confirm explicit testing authorization.
              </p>
            </header>

            <div className="p-gutter-md rounded bg-warning-container text-on-warning-container flex items-start gap-gutter-sm">
              <AlertTriangle className="w-5 h-5 shrink-0 mt-0.5" aria-hidden="true" />
              <div className="flex flex-col gap-gutter-xs">
                <div className="font-body text-label-md">Authorized Websites Only</div>
                <p className="font-body text-body-sm">
                  Only authorized websites may be tested. Ensure written permission or
                  ownership verification is documented before initiating automated crawling or
                  endpoint inspection.
                </p>
              </div>
            </div>

            <label
              className={`flex items-start gap-gutter-sm p-gutter-sm rounded border cursor-pointer ${
                authError
                  ? 'border-light-error bg-light-error-container/20'
                  : 'border-light-outline-variant bg-light-surface-container-low'
              }`}
            >
              <input
                type="checkbox"
                checked={scanConfig.authorizationConfirmed}
                onChange={(e) => {
                  setAuthError(null);
                  setScanConfig((prev) => ({
                    ...prev,
                    authorizationConfirmed: e.target.checked,
                  }));
                }}
                className="mt-0.5 rounded border-light-outline-variant text-light-primary focus:ring-light-primary"
              />
              <span className="font-body text-body-md text-light-on-surface">
                I confirm that I am authorized to assess the target website and approved
                domains listed below.
              </span>
            </label>
            {authError ? (
              <span className="font-body text-body-sm text-light-error">{authError}</span>
            ) : null}

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-gutter-md">
              <FormInput
                label="Authorized target domains"
                mono
                value={scanConfig.authorizedTargetDomains}
                onChange={(e) =>
                  setScanConfig((prev) => ({
                    ...prev,
                    authorizedTargetDomains: e.target.value,
                  }))
                }
              />
              <FormInput
                label="Approved third-party domains"
                mono
                value={scanConfig.approvedThirdPartyDomains}
                onChange={(e) =>
                  setScanConfig((prev) => ({
                    ...prev,
                    approvedThirdPartyDomains: e.target.value,
                  }))
                }
              />
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-3 gap-gutter-md">
              <FormInput
                label="Maximum pages to crawl"
                type="number"
                min={1}
                max={2000}
                mono
                value={scanConfig.maxPages}
                onChange={(e) =>
                  setScanConfig((prev) => ({
                    ...prev,
                    maxPages: Math.max(1, Number(e.target.value) || 1),
                  }))
                }
              />
              <FormInput
                label="Maximum crawl depth"
                type="number"
                min={1}
                max={10}
                mono
                value={scanConfig.maxDepth}
                onChange={(e) =>
                  setScanConfig((prev) => ({
                    ...prev,
                    maxDepth: Math.max(1, Number(e.target.value) || 1),
                  }))
                }
              />
              <FormInput
                label="Request timeout (ms)"
                type="number"
                min={1000}
                max={60000}
                step={500}
                mono
                value={scanConfig.requestTimeoutMs}
                onChange={(e) =>
                  setScanConfig((prev) => ({
                    ...prev,
                    requestTimeoutMs: Math.max(1000, Number(e.target.value) || 1000),
                  }))
                }
              />
            </div>
          </section>

          {/* SECTION C — SELECT COMPLIANCE FRAMEWORK */}
          <section className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-gutter-lg flex flex-col gap-gutter-md">
            <header className="flex flex-col sm:flex-row sm:items-center justify-between gap-gutter-sm border-b border-border-subtle pb-gutter-sm">
              <div>
                <h2 className="font-headline text-headline-md text-light-on-surface">
                  Section C — Select Compliance Framework
                </h2>
                <p className="font-body text-body-sm text-light-on-surface-variant">
                  Run HIPAA only, GDPR only, or both frameworks in one local pass.
                </p>
              </div>
              <div
                className="inline-flex rounded border border-light-outline-variant bg-light-surface-container-low p-gutter-xs gap-gutter-xs"
                role="group"
                aria-label="Framework selection mode"
              >
                {(
                  [
                    { id: 'hipaa', label: 'HIPAA only' },
                    { id: 'gdpr', label: 'GDPR only' },
                    { id: 'both', label: 'Both frameworks' },
                  ] as const
                ).map((opt) => {
                  const active = scanConfig.frameworkMode === opt.id;
                  return (
                    <button
                      key={opt.id}
                      type="button"
                      onClick={() =>
                        setScanConfig((prev) => ({ ...prev, frameworkMode: opt.id }))
                      }
                      className={`px-gutter-sm py-gutter-xs rounded font-body text-label-sm transition-colors duration-state-change ${
                        active
                          ? 'bg-light-primary text-light-on-primary'
                          : 'text-light-on-surface-variant hover:text-light-on-surface'
                      }`}
                    >
                      {opt.label}
                    </button>
                  );
                })}
              </div>
            </header>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-gutter-md items-stretch">
              {/* HIPAA Card */}
              <button
                type="button"
                onClick={() =>
                  setScanConfig((prev) => ({
                    ...prev,
                    frameworkMode:
                      prev.frameworkMode === 'both'
                        ? 'gdpr'
                        : prev.frameworkMode === 'gdpr'
                          ? 'both'
                          : 'hipaa',
                  }))
                }
                aria-pressed={
                  scanConfig.frameworkMode === 'hipaa' || scanConfig.frameworkMode === 'both'
                }
                className={`text-left h-full bg-light-surface-container-lowest rounded-md p-gutter-lg flex flex-col gap-gutter-sm transition-all duration-state-change hover:bg-light-surface-container-low ${
                  scanConfig.frameworkMode === 'hipaa' || scanConfig.frameworkMode === 'both'
                    ? 'border-2 border-light-tertiary'
                    : 'border border-light-outline-variant opacity-55'
                }`}
              >
                <div className="flex items-center justify-between gap-gutter-sm w-full">
                  <div className="flex items-center gap-gutter-sm">
                    <ShieldCheck className="w-5 h-5 text-light-tertiary" aria-hidden="true" />
                    <h3 className="font-headline text-headline-sm text-light-on-surface">
                      HIPAA Assessment
                    </h3>
                  </div>
                  <span className="font-body text-label-sm px-gutter-sm py-0.5 rounded-full bg-light-tertiary-container text-light-on-tertiary-container">
                    {scanConfig.frameworkMode === 'hipaa' ||
                    scanConfig.frameworkMode === 'both'
                      ? 'Selected'
                      : 'Excluded'}
                  </span>
                </div>
                <ul className="flex flex-col gap-gutter-xs pt-gutter-xs font-body text-body-md text-light-on-surface-variant">
                  {[
                    'Security safeguards',
                    'PHI exposure indicators',
                    'Authentication and access control',
                    'Audit control indicators',
                    'Transmission security',
                  ].map((item) => (
                    <li key={item} className="flex items-center gap-gutter-xs">
                      <Check className="w-4 h-4 text-light-tertiary shrink-0" aria-hidden="true" />
                      <span>{item}</span>
                    </li>
                  ))}
                </ul>
              </button>

              {/* GDPR Card */}
              <button
                type="button"
                onClick={() =>
                  setScanConfig((prev) => ({
                    ...prev,
                    frameworkMode:
                      prev.frameworkMode === 'both'
                        ? 'hipaa'
                        : prev.frameworkMode === 'hipaa'
                          ? 'both'
                          : 'gdpr',
                  }))
                }
                aria-pressed={
                  scanConfig.frameworkMode === 'gdpr' || scanConfig.frameworkMode === 'both'
                }
                className={`text-left h-full bg-light-surface-container-lowest rounded-md p-gutter-lg flex flex-col gap-gutter-sm transition-all duration-state-change hover:bg-light-surface-container-low ${
                  scanConfig.frameworkMode === 'gdpr' || scanConfig.frameworkMode === 'both'
                    ? 'border-2 border-light-secondary'
                    : 'border border-light-outline-variant opacity-55'
                }`}
              >
                <div className="flex items-center justify-between gap-gutter-sm w-full">
                  <div className="flex items-center gap-gutter-sm">
                    <Gavel className="w-5 h-5 text-light-secondary" aria-hidden="true" />
                    <h3 className="font-headline text-headline-sm text-light-on-surface">
                      GDPR Assessment
                    </h3>
                  </div>
                  <span className="font-body text-label-sm px-gutter-sm py-0.5 rounded-full bg-light-secondary-container text-light-on-secondary-container">
                    {scanConfig.frameworkMode === 'gdpr' ||
                    scanConfig.frameworkMode === 'both'
                      ? 'Selected'
                      : 'Excluded'}
                  </span>
                </div>
                <ul className="flex flex-col gap-gutter-xs pt-gutter-xs font-body text-body-md text-light-on-surface-variant">
                  {[
                    'Privacy policy',
                    'Cookie consent',
                    'Personal data collection',
                    'Data subject rights',
                    'Third-party trackers & transfers',
                  ].map((item) => (
                    <li key={item} className="flex items-center gap-gutter-xs">
                      <Check
                        className="w-4 h-4 text-light-secondary shrink-0"
                        aria-hidden="true"
                      />
                      <span>{item}</span>
                    </li>
                  ))}
                </ul>
              </button>
            </div>
          </section>

          {/* SECTION D — SCAN CONFIGURATION */}
          <section className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-gutter-lg flex flex-col gap-gutter-md">
            <header className="border-b border-border-subtle pb-gutter-sm">
              <h2 className="font-headline text-headline-md text-light-on-surface">
                Section D — Scan Configuration
              </h2>
              <p className="font-body text-body-sm text-light-on-surface-variant">
                Select local inspection modules to execute during this assessment.
              </p>
            </header>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-gutter-md">
              {(
                [
                  {
                    key: 'passiveAssessment',
                    label: 'Passive website assessment',
                    desc: 'Inspects headers, TLS configuration, and public HTML structure.',
                  },
                  {
                    key: 'browserInspection',
                    label: 'Browser-based inspection',
                    desc: 'Renders pages in a local headless browser for dynamic DOM & banners.',
                  },
                  {
                    key: 'cookieAndTrackerInspection',
                    label: 'Cookie and tracker inspection',
                    desc: 'Captures pre-consent cookies, local storage, and third-party beacons.',
                  },
                  {
                    key: 'apiEndpointInspection',
                    label: 'API endpoint inspection',
                    desc: 'Checks observed XHR/fetch endpoints for unencrypted or exposed fields.',
                  },
                ] as const
              ).map((mod) => (
                <label
                  key={mod.key}
                  className="flex items-start gap-gutter-sm p-gutter-md rounded border border-light-outline-variant bg-light-surface-container-low cursor-pointer"
                >
                  <input
                    type="checkbox"
                    checked={scanConfig.modules[mod.key]}
                    onChange={(e) =>
                      setScanConfig((prev) => ({
                        ...prev,
                        modules: {
                          ...prev.modules,
                          [mod.key]: e.target.checked,
                        },
                      }))
                    }
                    className="mt-0.5 rounded border-light-outline-variant text-light-primary focus:ring-light-primary"
                  />
                  <div className="flex flex-col gap-gutter-xs">
                    <span className="font-body text-label-md text-light-on-surface">
                      {mod.label}
                    </span>
                    <span className="font-body text-body-sm text-light-on-surface-variant">
                      {mod.desc}
                    </span>
                  </div>
                </label>
              ))}
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-gutter-md">
              <label className="flex items-start gap-gutter-sm p-gutter-md rounded border border-light-outline-variant bg-light-surface-container-low cursor-pointer">
                <input
                  type="checkbox"
                  checked={Boolean(scanConfig.modules.activeSecurityProbing)}
                  onChange={(e) =>
                    setScanConfig((prev) => ({
                      ...prev,
                      modules: {
                        ...prev.modules,
                        activeSecurityProbing: e.target.checked,
                      },
                    }))
                  }
                  className="mt-0.5 rounded border-light-outline-variant text-light-primary focus:ring-light-primary"
                />
                <div className="flex flex-col gap-gutter-xs">
                  <span className="font-body text-label-md text-light-on-surface">
                    Bounded active security canary probing
                  </span>
                  <span className="font-body text-body-sm text-light-on-surface-variant">
                    Runs safe, non-destructive reflected XSS, SQLi error, CORS reflection, and open-redirect canary probes within approved scope.
                  </span>
                </div>
              </label>

              <label className="flex items-start gap-gutter-sm p-gutter-md rounded border border-light-outline-variant bg-light-surface-container-low cursor-pointer">
                <input
                  type="checkbox"
                  checked={Boolean(scanConfig.modules.allowZapActive)}
                  onChange={(e) =>
                    setScanConfig((prev) => ({
                      ...prev,
                      modules: {
                        ...prev.modules,
                        allowZapActive: e.target.checked,
                      },
                    }))
                  }
                  className="mt-0.5 rounded border-light-outline-variant text-light-primary focus:ring-light-primary"
                />
                <div className="flex flex-col gap-gutter-xs">
                  <span className="font-body text-label-md text-light-on-surface">
                    Allow local OWASP ZAP active scan (when ZAP_ENABLED=true)
                  </span>
                  <span className="font-body text-body-sm text-light-on-surface-variant">
                    Gates optional local OWASP ZAP active scanning behind explicit scan authorization.
                  </span>
                </div>
              </label>
            </div>

            {scanConfig.modules.apiEndpointInspection ? (
              <div className="p-gutter-md rounded border border-light-outline-variant bg-light-surface-container-low flex flex-col gap-gutter-xs">
                <div className="flex items-center justify-between gap-gutter-sm">
                  <span className="font-body text-label-md text-light-on-surface">
                    OpenAPI 3.x / Swagger Specification (JSON or YAML, optional)
                  </span>
                  <label className="font-body text-label-sm text-light-secondary cursor-pointer hover:underline">
                    Upload Spec File
                    <input
                      type="file"
                      accept=".json,.yaml,.yml"
                      className="sr-only"
                      onChange={(e) => {
                        const file = e.target.files?.[0];
                        if (!file) return;
                        void file.text().then((text) =>
                          setScanConfig((prev) => ({ ...prev, openapiSpecRaw: text })),
                        );
                      }}
                    />
                  </label>
                </div>
                <textarea
                  rows={4}
                  value={scanConfig.openapiSpecRaw ?? ''}
                  onChange={(e) =>
                    setScanConfig((prev) => ({ ...prev, openapiSpecRaw: e.target.value }))
                  }
                  placeholder='{"openapi": "3.0.3", "paths": {"/api/patients": {"get": {}}}}'
                  className="w-full px-gutter-sm py-gutter-xs rounded border border-light-outline-variant bg-light-surface-container-lowest font-mono text-mono-sm text-light-on-surface"
                />
              </div>
            ) : null}

            <label className="flex items-start gap-gutter-sm p-gutter-md rounded border border-light-outline-variant bg-light-surface-container-low cursor-pointer">
              <input
                type="checkbox"
                checked={scanConfig.modules.syntheticAuthTesting}
                onChange={(e) =>
                  setScanConfig((prev) => ({
                    ...prev,
                    modules: {
                      ...prev.modules,
                      syntheticAuthTesting: e.target.checked,
                    },
                  }))
                }
                className="mt-0.5 rounded border-light-outline-variant text-light-primary focus:ring-light-primary"
              />
              <div className="flex flex-col gap-gutter-xs">
                <span className="font-body text-label-md text-light-on-surface">
                  Authentication testing with explicitly provided synthetic test accounts
                </span>
                <span className="font-body text-body-sm text-light-on-surface-variant">
                  Never use real patient or customer credentials. Synthetic credentials stay in
                  volatile local memory only.
                </span>
              </div>
            </label>

            {scanConfig.modules.syntheticAuthTesting ? (
              <div className="p-gutter-md rounded border border-light-tertiary/40 bg-light-surface-container-low grid grid-cols-1 sm:grid-cols-2 gap-gutter-sm">
                <div className="sm:col-span-2 font-body text-body-sm text-light-on-surface">
                  <strong>Volatile Synthetic Account Configuration</strong> — Held in RAM for this scan run only; never saved to disk or reports.
                </div>
                <FormInput
                  label="Synthetic Login URL"
                  mono
                  value={scanConfig.syntheticAccount?.loginUrl ?? ''}
                  placeholder="https://example.org/login"
                  onChange={(e) =>
                    setScanConfig((prev) => ({
                      ...prev,
                      syntheticAccount: {
                        loginUrl: e.target.value,
                        usernameField: prev.syntheticAccount?.usernameField ?? 'username',
                        passwordField: prev.syntheticAccount?.passwordField ?? 'password',
                        username: prev.syntheticAccount?.username ?? '',
                        password: prev.syntheticAccount?.password ?? '',
                        logoutUrl: prev.syntheticAccount?.logoutUrl ?? '',
                        profileUrl: prev.syntheticAccount?.profileUrl ?? '',
                        crossAccountResourceUrl:
                          prev.syntheticAccount?.crossAccountResourceUrl ?? '',
                        dsarExportUrl: prev.syntheticAccount?.dsarExportUrl ?? '',
                      },
                    }))
                  }
                />
                <FormInput
                  label="Primary Synthetic Username / Email"
                  value={scanConfig.syntheticAccount?.username ?? ''}
                  placeholder="synthetic-user-1@example.org"
                  onChange={(e) =>
                    setScanConfig((prev) => ({
                      ...prev,
                      syntheticAccount: {
                        ...(prev.syntheticAccount ?? {
                          loginUrl: '',
                          usernameField: 'username',
                          passwordField: 'password',
                          username: '',
                          password: '',
                        }),
                        username: e.target.value,
                      },
                    }))
                  }
                />
                <FormInput
                  label="Primary Synthetic Password"
                  type="password"
                  value={scanConfig.syntheticAccount?.password ?? ''}
                  placeholder="Ephemeral password"
                  onChange={(e) =>
                    setScanConfig((prev) => ({
                      ...prev,
                      syntheticAccount: {
                        ...(prev.syntheticAccount ?? {
                          loginUrl: '',
                          usernameField: 'username',
                          passwordField: 'password',
                          username: '',
                          password: '',
                        }),
                        password: e.target.value,
                      },
                    }))
                  }
                />
                <FormInput
                  label="Cross-Account Isolation Target URL (IDOR Check)"
                  mono
                  value={scanConfig.syntheticAccount?.crossAccountResourceUrl ?? ''}
                  placeholder="https://example.org/api/users/2"
                  onChange={(e) =>
                    setScanConfig((prev) => ({
                      ...prev,
                      syntheticAccount: {
                        ...(prev.syntheticAccount ?? {
                          loginUrl: '',
                          usernameField: 'username',
                          passwordField: 'password',
                          username: '',
                          password: '',
                        }),
                        crossAccountResourceUrl: e.target.value,
                      },
                    }))
                  }
                />
                <FormInput
                  label="Profile & Logout URL (Optional)"
                  mono
                  value={scanConfig.syntheticAccount?.logoutUrl ?? ''}
                  placeholder="https://example.org/logout"
                  onChange={(e) =>
                    setScanConfig((prev) => ({
                      ...prev,
                      syntheticAccount: {
                        ...(prev.syntheticAccount ?? {
                          loginUrl: '',
                          usernameField: 'username',
                          passwordField: 'password',
                          username: '',
                          password: '',
                        }),
                        logoutUrl: e.target.value,
                      },
                    }))
                  }
                />
                <FormInput
                  label="DSAR Export URL (Optional)"
                  mono
                  value={scanConfig.syntheticAccount?.dsarExportUrl ?? ''}
                  placeholder="https://example.org/privacy/export"
                  onChange={(e) =>
                    setScanConfig((prev) => ({
                      ...prev,
                      syntheticAccount: {
                        ...(prev.syntheticAccount ?? {
                          loginUrl: '',
                          usernameField: 'username',
                          passwordField: 'password',
                          username: '',
                          password: '',
                        }),
                        dsarExportUrl: e.target.value,
                      },
                    }))
                  }
                />
              </div>
            ) : null}
          </section>
        </div>

        {/* Right Column: SECTION E — PRIVACY SETTINGS */}
        <div className="xl:col-span-1 flex flex-col gap-gutter-lg xl:sticky xl:top-24">
          <section className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-gutter-lg flex flex-col gap-gutter-md">
            <header className="flex items-center gap-gutter-sm border-b border-border-subtle pb-gutter-sm">
              <span className="w-9 h-9 rounded bg-light-secondary-container text-light-on-secondary-container flex items-center justify-center shrink-0">
                <ShieldAlert className="w-5 h-5" aria-hidden="true" />
              </span>
              <div>
                <h2 className="font-headline text-headline-md text-light-on-surface">
                  Section E — Privacy Settings
                </h2>
                <p className="font-body text-body-sm text-light-on-surface-variant">
                  Local-first execution safeguards
                </p>
              </div>
            </header>

            <ul className="flex flex-col gap-gutter-sm">
              <li className="flex items-center justify-between gap-gutter-sm py-gutter-xs border-b border-border-subtle">
                <span className="flex items-center gap-gutter-sm font-body text-body-md text-light-on-surface">
                  <Laptop className="w-4 h-4 text-light-secondary" aria-hidden="true" />
                  Local-only processing
                </span>
                <span className="font-mono text-mono-sm text-success font-bold">Enabled</span>
              </li>
              <li className="flex items-center justify-between gap-gutter-sm py-gutter-xs border-b border-border-subtle">
                <span className="flex items-center gap-gutter-sm font-body text-body-md text-light-on-surface">
                  <CloudOff className="w-4 h-4 text-light-secondary" aria-hidden="true" />
                  No external AI APIs
                </span>
                <span className="font-mono text-mono-sm text-success font-bold">Enforced</span>
              </li>
              <li className="flex items-center justify-between gap-gutter-sm py-gutter-xs border-b border-border-subtle">
                <span className="flex items-center gap-gutter-sm font-body text-body-md text-light-on-surface">
                  <DatabaseBackup className="w-4 h-4 text-light-secondary" aria-hidden="true" />
                  No cloud report uploads
                </span>
                <span className="font-mono text-mono-sm text-success font-bold">Enforced</span>
              </li>
              <li className="flex items-center justify-between gap-gutter-sm py-gutter-xs border-b border-border-subtle">
                <span className="flex items-center gap-gutter-sm font-body text-body-md text-light-on-surface">
                  <EyeOff className="w-4 h-4 text-light-secondary" aria-hidden="true" />
                  Sensitive-data redaction
                </span>
                <span className="font-mono text-mono-sm text-success font-bold">Active</span>
              </li>
              <li className="flex items-center justify-between gap-gutter-sm py-gutter-xs border-b border-border-subtle">
                <span className="flex items-center gap-gutter-sm font-body text-body-md text-light-on-surface">
                  <Network className="w-4 h-4 text-light-secondary" aria-hidden="true" />
                  Outbound network scope
                </span>
                <span className="font-mono text-mono-sm text-light-tertiary font-bold">
                  Target Scope
                </span>
              </li>
              <li className="flex items-center justify-between gap-gutter-sm py-gutter-xs">
                <span className="flex items-center gap-gutter-sm font-body text-body-md text-light-on-surface">
                  <HardDrive className="w-4 h-4 text-light-secondary" aria-hidden="true" />
                  Local evidence path
                </span>
                <span className="font-mono text-mono-sm text-light-on-surface-variant truncate max-w-[140px]">
                  {settings?.evidenceStoragePath ?? './local-data/evidence'}
                </span>
              </li>
            </ul>

            <p className="font-body text-body-sm text-light-on-surface-variant bg-light-surface-container-low p-gutter-sm rounded border border-border-subtle">
              App-level privacy safeguards disable external telemetry and cloud uploads.
              Verify host-level firewall rules if strict network isolation is required.
            </p>

            <div className="pt-gutter-sm flex flex-col gap-gutter-sm">
              <button
                type="submit"
                className="w-full inline-flex items-center justify-center gap-gutter-sm px-gutter-md py-gutter-sm bg-light-primary text-light-on-primary rounded font-body text-label-lg hover:bg-light-primary-container transition-colors duration-state-change"
              >
                <Play className="w-4 h-4" aria-hidden="true" />
                <span>Start Compliance Assessment</span>
              </button>

              <button
                type="button"
                onClick={handleSaveConfig}
                className="w-full inline-flex items-center justify-center gap-gutter-sm px-gutter-md py-gutter-sm bg-light-surface-container-lowest text-light-on-surface border border-light-outline-variant rounded font-body text-label-lg hover:bg-light-surface-container transition-colors duration-state-change"
              >
                <Save className="w-4 h-4" aria-hidden="true" />
                <span>Save Configuration</span>
              </button>
            </div>
          </section>
        </div>
      </form>

      <ConfirmationDialog
        open={confirmOpen}
        title="Confirm Authorized Assessment"
        description="You are about to launch a simulated local compliance assessment workflow in the frontend workspace."
        confirmLabel="Begin Assessment"
        cancelLabel="Review Settings"
        onConfirm={handleConfirmStart}
        onCancel={() => setConfirmOpen(false)}
      >
        <div className="flex flex-col gap-gutter-xs font-mono text-mono-sm text-light-on-surface">
          <div>Target: {scanConfig.targetUrl}</div>
          <div>
            Frameworks:{' '}
            {scanConfig.frameworkMode === 'both'
              ? 'HIPAA + GDPR'
              : scanConfig.frameworkMode.toUpperCase()}
          </div>
          <div>
            Limits: max {scanConfig.maxPages} pages, depth {scanConfig.maxDepth}
          </div>
        </div>
      </ConfirmationDialog>
    </div>
  );
};
