import React from 'react';
import { Gavel, ShieldCheck } from 'lucide-react';
import type { FrameworkSummary } from '../../types/compliance';

interface FrameworkSummaryPanelProps {
  summary: FrameworkSummary;
}

export const FrameworkSummaryPanel: React.FC<FrameworkSummaryPanelProps> = ({ summary }) => {
  const isHipaa = summary.framework === 'HIPAA';
  const passPercent =
    summary.totalControls > 0
      ? Math.round((summary.passed / summary.totalControls) * 100)
      : 0;

  const passedWidth =
    summary.totalControls > 0 ? (summary.passed / summary.totalControls) * 100 : 0;
  const failedWidth =
    summary.totalControls > 0 ? (summary.failed / summary.totalControls) * 100 : 0;
  const warningWidth =
    summary.totalControls > 0 ? (summary.warnings / summary.totalControls) * 100 : 0;
  const manualWidth =
    summary.totalControls > 0 ? (summary.manualReview / summary.totalControls) * 100 : 0;

  return (
    <article className="h-full bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-gutter-lg flex flex-col gap-gutter-md">
      <header className="flex items-center justify-between gap-gutter-md">
        <div className="flex items-center gap-gutter-sm">
          <span
            className={`w-9 h-9 rounded flex items-center justify-center shrink-0 ${
              isHipaa
                ? 'bg-light-tertiary-container text-light-on-tertiary-container'
                : 'bg-light-secondary-container text-light-on-secondary-container'
            }`}
          >
            {isHipaa ? (
              <ShieldCheck className="w-5 h-5" aria-hidden="true" />
            ) : (
              <Gavel className="w-5 h-5" aria-hidden="true" />
            )}
          </span>
          <div>
            <h2 className="font-headline text-headline-md text-light-on-surface">
              {isHipaa ? 'HIPAA Assessment Summary' : 'GDPR Assessment Summary'}
            </h2>
            <p className="font-body text-body-sm text-light-on-surface-variant">
              Controls evaluated:{' '}
              <span className="font-mono tabular-nums font-bold text-light-on-surface">
                {summary.totalControls}
              </span>
              {typeof summary.notTested === 'number' && summary.notTested > 0 ? (
                <span>
                  {' '}• Not tested:{' '}
                  <span className="font-mono tabular-nums font-bold">{summary.notTested}</span>
                </span>
              ) : null}
            </p>
            <p className="font-body text-body-sm text-light-on-surface-variant">
              Automated coverage:{' '}
              <span className="font-mono tabular-nums font-bold text-light-on-surface">
                {summary.automatedCoveragePercent ?? 0}%
              </span>{' '}
              • Manual evidence:{' '}
              <span className="font-mono tabular-nums font-bold text-light-on-surface">
                {summary.manualCoveragePercent ?? 0}%
              </span>
            </p>
          </div>
        </div>
        <span
          className={`inline-flex items-center px-gutter-sm py-gutter-xs rounded-full font-body text-label-sm whitespace-nowrap ${
            passPercent >= 76
              ? 'bg-success-container text-on-success-container'
              : 'bg-warning-container text-on-warning-container'
          }`}
        >
          {passPercent}% Passed
        </span>
      </header>

      {/* Segmented Outcome Bar */}
      <div
        className="w-full h-2.5 rounded-full bg-light-surface-container overflow-hidden flex"
        aria-label={`${summary.framework} control outcomes`}
      >
        <div
          className="bg-success h-full"
          style={{ width: `${passedWidth}%` }}
          title={`Passed: ${summary.passed}`}
        />
        <div
          className="bg-light-error h-full"
          style={{ width: `${failedWidth}%` }}
          title={`Failed: ${summary.failed}`}
        />
        <div
          className="bg-warning h-full"
          style={{ width: `${warningWidth}%` }}
          title={`Warnings: ${summary.warnings}`}
        />
        <div
          className="bg-light-tertiary h-full"
          style={{ width: `${manualWidth}%` }}
          title={`Manual review: ${summary.manualReview}`}
        />
      </div>

      <div className="grid grid-cols-2 sm:grid-cols-4 gap-gutter-md pt-gutter-xs">
        <div className="p-gutter-sm rounded bg-light-surface-container-low">
          <div className="font-body text-body-sm text-light-on-surface-variant">
            Passed checks
          </div>
          <div className="font-headline text-headline-md text-success tabular-nums">
            {summary.passed}
          </div>
        </div>
        <div className="p-gutter-sm rounded bg-light-surface-container-low">
          <div className="font-body text-body-sm text-light-on-surface-variant">
            Failed checks
          </div>
          <div className="font-headline text-headline-md text-light-error tabular-nums">
            {summary.failed}
          </div>
        </div>
        <div className="p-gutter-sm rounded bg-light-surface-container-low">
          <div className="font-body text-body-sm text-light-on-surface-variant">Warnings</div>
          <div className="font-headline text-headline-md text-warning tabular-nums">
            {summary.warnings}
          </div>
        </div>
        <div className="p-gutter-sm rounded bg-light-surface-container-low">
          <div className="font-body text-body-sm text-light-on-surface-variant">
            Manual review
          </div>
          <div className="font-headline text-headline-md text-light-tertiary tabular-nums">
            {summary.manualReview}
          </div>
        </div>
      </div>
    </article>
  );
};
