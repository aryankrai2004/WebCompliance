import React, { useState } from 'react';
import {
  CheckCircle2,
  Circle,
  Clock,
  FileText,
  Loader2,
  Pause,
  Play,
  Radar,
  Square,
  XCircle,
} from 'lucide-react';
import { Link, useNavigate } from 'react-router-dom';
import { apiConfig } from '../../services/apiClient';
import { ROUTES } from '../../constants/routes';
import { useAppState } from '../../context/AppStateContext';
import { useDocumentTitle } from '../../hooks/useDocumentTitle';
import { formatDuration } from '../../utils/formatters';
import { ConfirmationDialog } from '../../components/common/ConfirmationDialog';
import { EmptyState } from '../../components/common/EmptyState';
import { FrameworkBadge } from '../../components/common/FrameworkBadge';
import { IllustrativeNotice } from '../../components/common/IllustrativeNotice';
import { PageHeader } from '../../components/common/PageHeader';
import { ProgressBar } from '../../components/common/ProgressBar';
import { StatusBadge } from '../../components/common/StatusBadge';

export const ScanExecutionPage: React.FC = () => {
  useDocumentTitle('Scan Execution');
  const navigate = useNavigate();
  const {
    activeExecution,
    pauseScanExecution,
    resumeScanExecution,
    cancelScanExecution,
  } = useAppState();

  const [confirmCancel, setConfirmCancel] = useState(false);

  if (!activeExecution) {
    return (
      <div className="flex flex-col gap-gutter-lg">
        <PageHeader
          title="Scan Execution"
          subtitle="Monitor live compliance assessment stages, timestamps, and activity logs."
        />
        <EmptyState
          title="No Active Scan Execution"
          description="Configure a target website and framework scope on the New Website Scan screen to start an assessment."
          icon={<Radar className="w-5 h-5" aria-hidden="true" />}
          action={
            <Link
              to={ROUTES.NEW_SCAN}
              className="inline-flex items-center gap-gutter-sm px-gutter-md py-gutter-sm rounded bg-light-primary text-light-on-primary font-body text-label-lg hover:bg-light-primary-container"
            >
              <Radar className="w-4 h-4" aria-hidden="true" />
              <span>Configure New Scan</span>
            </Link>
          }
        />
      </div>
    );
  }

  const isRunning = activeExecution.status === 'running';
  const isPaused = activeExecution.status === 'paused';
  const isCompleted = activeExecution.status === 'completed';

  return (
    <div className="flex flex-col gap-gutter-lg">
      <PageHeader
        title="Scan Execution"
        subtitle={`Tracking assessment ${activeExecution.scanId} against ${activeExecution.targetUrl}`}
        badge={<StatusBadge status={activeExecution.status} />}
        actions={
          <div className="flex flex-wrap items-center gap-gutter-sm">
            {isRunning ? (
              <button
                type="button"
                onClick={pauseScanExecution}
                className="inline-flex items-center gap-gutter-xs px-gutter-md py-gutter-sm rounded border border-light-outline-variant bg-light-surface-container-lowest text-light-on-surface font-body text-label-lg hover:bg-light-surface-container"
              >
                <Pause className="w-4 h-4" aria-hidden="true" />
                <span>Pause</span>
              </button>
            ) : null}

            {isPaused ? (
              <button
                type="button"
                onClick={resumeScanExecution}
                className="inline-flex items-center gap-gutter-xs px-gutter-md py-gutter-sm rounded bg-light-secondary text-light-on-secondary font-body text-label-lg hover:bg-light-secondary/90"
              >
                <Play className="w-4 h-4" aria-hidden="true" />
                <span>Resume</span>
              </button>
            ) : null}

            {isRunning || isPaused ? (
              <button
                type="button"
                onClick={() => setConfirmCancel(true)}
                className="inline-flex items-center gap-gutter-xs px-gutter-md py-gutter-sm rounded border border-light-error/40 bg-light-surface-container-lowest text-light-error font-body text-label-lg hover:bg-light-error-container/30"
              >
                <Square className="w-4 h-4" aria-hidden="true" />
                <span>Cancel Scan</span>
              </button>
            ) : null}

            {isCompleted ? (
              <button
                type="button"
                onClick={() => navigate(ROUTES.FINDINGS)}
                className="inline-flex items-center gap-gutter-xs px-gutter-md py-gutter-sm rounded bg-light-primary text-light-on-primary font-body text-label-lg hover:bg-light-primary-container"
              >
                <FileText className="w-4 h-4" aria-hidden="true" />
                <span>View Results</span>
              </button>
            ) : null}
          </div>
        }
      />

      {apiConfig.useMockData ? (
        <IllustrativeNotice message="Frontend mock mode active: displaying simulated step progression until connected to FastAPI." />
      ) : null}

      {/* Overview Header Card */}
      <section className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-gutter-lg flex flex-col gap-gutter-md">
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-gutter-md">
          <div>
            <div className="font-body text-label-sm text-light-on-surface-variant">Scan ID</div>
            <div className="font-mono text-mono-md text-light-on-surface font-bold">
              {activeExecution.scanId}
            </div>
          </div>
          <div>
            <div className="font-body text-label-sm text-light-on-surface-variant">
              Frameworks
            </div>
            <div className="pt-0.5">
              <FrameworkBadge framework={activeExecution.frameworks} />
            </div>
          </div>
          <div>
            <div className="font-body text-label-sm text-light-on-surface-variant">
              Current Stage
            </div>
            <div className="font-body text-body-md text-light-on-surface font-bold">
              {activeExecution.currentStage}
            </div>
          </div>
          <div>
            <div className="font-body text-label-sm text-light-on-surface-variant">
              Elapsed / Pages
            </div>
            <div className="font-mono text-mono-md text-light-on-surface tabular-nums">
              {formatDuration(activeExecution.elapsedSeconds)} · {activeExecution.pagesScanned}/
              {activeExecution.totalPagesPlanned} pages
            </div>
          </div>
        </div>

        <ProgressBar
          value={activeExecution.progressPercent}
          label="Overall Assessment Progress"
          showPercent
          barClassName={
            activeExecution.status === 'cancelled'
              ? 'bg-light-error'
              : activeExecution.status === 'completed'
                ? 'bg-success'
                : 'bg-light-secondary'
          }
        />
      </section>

      {isCompleted &&
      (activeExecution.securitySummary ||
        activeExecution.consentSummary ||
        activeExecution.syntheticAuthSummary) ? (
        <section className="grid grid-cols-1 md:grid-cols-3 gap-gutter-md">
          {activeExecution.securitySummary ? (
            <article className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-gutter-md flex flex-col gap-gutter-xs">
              <h3 className="font-headline text-headline-sm text-light-on-surface">
                Security &amp; TLS Telemetry
              </h3>
              <pre className="font-mono text-mono-sm text-light-on-surface-variant whitespace-pre-wrap break-words max-h-40 overflow-y-auto">
                {JSON.stringify(activeExecution.securitySummary, null, 2)}
              </pre>
            </article>
          ) : null}
          {activeExecution.consentSummary ? (
            <article className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-gutter-md flex flex-col gap-gutter-xs">
              <h3 className="font-headline text-headline-sm text-light-on-surface">
                Consent State Machine Telemetry
              </h3>
              <pre className="font-mono text-mono-sm text-light-on-surface-variant whitespace-pre-wrap break-words max-h-40 overflow-y-auto">
                {JSON.stringify(activeExecution.consentSummary, null, 2)}
              </pre>
            </article>
          ) : null}
          {activeExecution.syntheticAuthSummary ? (
            <article className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-gutter-md flex flex-col gap-gutter-xs">
              <h3 className="font-headline text-headline-sm text-light-on-surface">
                Synthetic Auth &amp; Isolation Telemetry
              </h3>
              <pre className="font-mono text-mono-sm text-light-on-surface-variant whitespace-pre-wrap break-words max-h-40 overflow-y-auto">
                {JSON.stringify(activeExecution.syntheticAuthSummary, null, 2)}
              </pre>
            </article>
          ) : null}
        </section>
      ) : null}

      {/* Steps + Activity Log */}
      <section className="grid grid-cols-1 lg:grid-cols-2 gap-gutter-lg items-start">
        {/* Steps */}
        <article className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-gutter-lg flex flex-col gap-gutter-md">
          <h2 className="font-headline text-headline-md text-light-on-surface">
            Assessment Stages
          </h2>
          <ol className="flex flex-col gap-gutter-sm">
            {activeExecution.steps.map((step) => {
              const icon =
                step.status === 'completed' ? (
                  <CheckCircle2 className="w-5 h-5 text-success shrink-0" aria-hidden="true" />
                ) : step.status === 'in_progress' ? (
                  <Loader2
                    className="w-5 h-5 text-info animate-spin shrink-0"
                    aria-hidden="true"
                  />
                ) : step.status === 'paused' ? (
                  <Clock className="w-5 h-5 text-warning shrink-0" aria-hidden="true" />
                ) : step.status === 'cancelled' ? (
                  <XCircle className="w-5 h-5 text-light-error shrink-0" aria-hidden="true" />
                ) : (
                  <Circle
                    className="w-5 h-5 text-light-outline shrink-0"
                    aria-hidden="true"
                  />
                );

              return (
                <li
                  key={step.id}
                  className="p-gutter-sm rounded border border-border-subtle bg-light-surface-container-low flex items-start gap-gutter-sm"
                >
                  <div className="mt-0.5">{icon}</div>
                  <div className="flex flex-col gap-0.5 min-w-0">
                    <div className="font-body text-label-md text-light-on-surface">
                      {step.label}
                    </div>
                    <div className="font-body text-body-sm text-light-on-surface-variant">
                      {step.description}
                    </div>
                  </div>
                </li>
              );
            })}
          </ol>
        </article>

        {/* Timestamped Activity Log */}
        <article className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-gutter-lg flex flex-col gap-gutter-md">
          <div className="flex items-center justify-between">
            <h2 className="font-headline text-headline-md text-light-on-surface">
              Execution Activity Log
            </h2>
            <span className="font-mono text-mono-sm text-light-on-surface-variant">
              Started {activeExecution.startedAt}
            </span>
          </div>
          <div className="max-h-96 overflow-y-auto flex flex-col gap-gutter-xs p-gutter-sm rounded bg-light-surface-container-low border border-border-subtle font-mono text-mono-sm">
            {activeExecution.logs.map((entry) => {
              const levelColor =
                entry.level === 'PASS'
                  ? 'text-success'
                  : entry.level === 'WARN'
                    ? 'text-warning'
                    : entry.level === 'ERROR'
                      ? 'text-light-error'
                      : 'text-light-tertiary';
              return (
                <div key={entry.id} className="py-1 border-b border-border-subtle last:border-0">
                  <span className="text-light-on-surface-variant">[{entry.timestamp}]</span>{' '}
                  <span className={`font-bold ${levelColor}`}>{entry.level}</span>{' '}
                  <span className="text-light-on-surface">{entry.message}</span>
                </div>
              );
            })}
          </div>
        </article>
      </section>

      <ConfirmationDialog
        open={confirmCancel}
        title="Cancel Active Assessment?"
        description="Stopping the assessment now will abort remaining compliance checks for this target."
        confirmLabel="Cancel Assessment"
        cancelLabel="Continue Running"
        onConfirm={() => {
          setConfirmCancel(false);
          cancelScanExecution();
        }}
        onCancel={() => setConfirmCancel(false)}
      />
    </div>
  );
};
