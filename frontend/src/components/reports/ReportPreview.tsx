import React, { useState } from 'react';
import { FileDown, FileSpreadsheet, Printer } from 'lucide-react';
import { apiConfig } from '../../services/apiClient';
import { reportsService } from '../../services/reportsService';
import type { Finding, ReportRecord } from '../../types/compliance';
import { exportAsCsv, exportAsJson, triggerPrintableReportPdf } from '../../utils/exporters';
import { FrameworkBadge } from '../common/FrameworkBadge';
import { SeverityBadge } from '../common/SeverityBadge';
import { StatusBadge } from '../common/StatusBadge';

interface ReportPreviewProps {
  report: ReportRecord | null;
  findings: Finding[];
}

export const ReportPreview: React.FC<ReportPreviewProps> = ({ report, findings }) => {
  const [downloadError, setDownloadError] = useState<string | null>(null);

  if (!report) {
    return (
      <div className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-gutter-xl text-center">
        <p className="font-body text-body-md text-light-on-surface-variant">
          Select a report from the list to preview its executive summary and findings.
        </p>
      </div>
    );
  }

  const relatedFindings = findings.filter(
    (f) =>
      f.scanId === report.scanId &&
      (report.framework === 'BOTH' || f.framework === report.framework),
  );

  const runAuthenticatedDownload = (format: 'pdf' | 'xlsx' | 'json' | 'csv') => {
    setDownloadError(null);
    void reportsService.downloadReportFile(report.id, format).catch((err) => {
      setDownloadError(err instanceof Error ? err.message : 'Unable to download report.');
    });
  };

  const handleExportPdf = () => {
    if (!apiConfig.useMockData && !report.isIllustrative) {
      runAuthenticatedDownload('pdf');
      return;
    }
    triggerPrintableReportPdf();
  };

  const handleExportJson = () => {
    if (!apiConfig.useMockData && !report.isIllustrative) {
      runAuthenticatedDownload('json');
      return;
    }
    exportAsJson(`report-${report.id}`, {
      report,
      findings: relatedFindings,
      disclaimer:
        'Generated locally by WebCompliance Scanner. Automated checks do not constitute legal or regulatory certification.',
    });
  };

  const handleExportCsv = () => {
    if (!apiConfig.useMockData && !report.isIllustrative) {
      runAuthenticatedDownload('csv');
      return;
    }
    exportAsCsv(
      `report-${report.id}`,
      ['Finding ID', 'Framework', 'Severity', 'Status', 'Control Ref', 'Title', 'Affected URL'],
      relatedFindings.map((f) => [
        f.id,
        f.framework,
        f.severity,
        f.assessmentStatus,
        f.controlReference,
        f.title,
        f.affectedUrl,
      ]),
    );
  };

  const handleExportExcel = () => {
    if (!apiConfig.useMockData && !report.isIllustrative) {
      runAuthenticatedDownload('xlsx');
      return;
    }
    window.open(reportsService.getDownloadUrl(report.id, 'xlsx'), '_blank', 'noopener,noreferrer');
  };

  return (
    <article className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-gutter-lg flex flex-col gap-gutter-lg">
      <header className="flex flex-col sm:flex-row sm:items-start justify-between gap-gutter-md border-b border-border-subtle pb-gutter-md">
        <div className="flex flex-col gap-gutter-xs">
          <div className="flex flex-wrap items-center gap-gutter-sm">
            <FrameworkBadge framework={report.framework} />
            <span className="font-mono text-mono-sm text-light-on-surface-variant">
              {report.id} · Scan {report.scanId}
            </span>
            {report.isIllustrative ? (
              <span className="px-2 py-0.5 rounded-full bg-warning-container text-on-warning-container font-body text-label-sm">
                Illustrative Sample
              </span>
            ) : null}
          </div>
          <h2 className="font-headline text-headline-md text-light-on-surface">
            {report.title}
          </h2>
          <p className="font-mono text-mono-sm text-light-on-surface-variant break-all">
            Target: {report.targetUrl} · Generated {report.generatedAt} by {report.generatedBy}
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-gutter-xs shrink-0">
          <button
            type="button"
            onClick={handleExportPdf}
            className="inline-flex items-center gap-1.5 px-gutter-sm py-gutter-xs rounded bg-light-primary text-light-on-primary font-body text-label-md hover:bg-light-primary-container transition-colors duration-state-change"
          >
            <Printer className="w-4 h-4" aria-hidden="true" />
            <span>Download PDF</span>
          </button>
          <button
            type="button"
            onClick={handleExportJson}
            className="inline-flex items-center gap-1.5 px-gutter-sm py-gutter-xs rounded border border-light-outline-variant bg-light-surface-container-lowest text-light-on-surface font-body text-label-md hover:bg-light-surface-container transition-colors duration-state-change"
          >
            <FileDown className="w-4 h-4" aria-hidden="true" />
            <span>Export JSON</span>
          </button>
          <button
            type="button"
            onClick={handleExportExcel}
            className="inline-flex items-center gap-1.5 px-gutter-sm py-gutter-xs rounded border border-light-outline-variant bg-light-surface-container-lowest text-light-on-surface font-body text-label-md hover:bg-light-surface-container transition-colors duration-state-change"
          >
            <FileSpreadsheet className="w-4 h-4 text-success" aria-hidden="true" />
            <span>Export Excel (.xlsx)</span>
          </button>
          <button
            type="button"
            onClick={handleExportCsv}
            className="inline-flex items-center gap-1.5 px-gutter-sm py-gutter-xs rounded border border-light-outline-variant bg-light-surface-container-lowest text-light-on-surface font-body text-label-md hover:bg-light-surface-container transition-colors duration-state-change"
          >
            <FileSpreadsheet className="w-4 h-4" aria-hidden="true" />
            <span>Export CSV</span>
          </button>
        </div>
      </header>

      {downloadError ? (
        <div
          role="alert"
          className="px-gutter-md py-gutter-xs rounded bg-light-error-container text-light-on-error-container font-body text-body-sm"
        >
          {downloadError}
        </div>
      ) : null}

      <div className="grid grid-cols-3 gap-gutter-md">
        <div className="p-gutter-sm rounded bg-light-surface-container-low">
          <div className="font-body text-body-sm text-light-on-surface-variant">
            Total Findings
          </div>
          <div className="font-headline text-headline-md text-light-on-surface tabular-nums">
            {report.totalFindings}
          </div>
        </div>
        <div className="p-gutter-sm rounded bg-light-surface-container-low">
          <div className="font-body text-body-sm text-light-on-surface-variant">Critical</div>
          <div className="font-headline text-headline-md text-light-error tabular-nums">
            {report.criticalCount}
          </div>
        </div>
        <div className="p-gutter-sm rounded bg-light-surface-container-low">
          <div className="font-body text-body-sm text-light-on-surface-variant">High</div>
          <div className="font-headline text-headline-md text-light-primary tabular-nums">
            {report.highCount}
          </div>
        </div>
      </div>

      <p className="font-body text-body-md text-light-on-surface-variant">
        {report.summaryNote}
      </p>

      <div className="flex flex-col gap-gutter-sm">
        <h3 className="font-headline text-headline-sm text-light-on-surface">
          Included Technical Findings ({relatedFindings.length})
        </h3>
        {relatedFindings.length === 0 ? (
          <p className="font-body text-body-sm text-light-on-surface-variant">
            No open technical findings recorded for this scan scope.
          </p>
        ) : (
          <div className="flex flex-col gap-gutter-sm">
            {relatedFindings.map((f) => (
              <div
                key={f.id}
                className="p-gutter-md rounded border border-border-subtle bg-light-surface-container-low flex flex-col gap-gutter-xs"
              >
                <div className="flex flex-wrap items-center justify-between gap-gutter-sm">
                  <div className="flex flex-wrap items-center gap-gutter-xs">
                    <span className="font-mono text-mono-sm text-light-on-surface-variant">
                      {f.id}
                    </span>
                    <FrameworkBadge framework={f.framework} />
                    <SeverityBadge severity={f.severity} />
                    <StatusBadge status={f.assessmentStatus} compact />
                  </div>
                  <span className="font-mono text-mono-sm text-light-tertiary">
                    {f.controlReference}
                  </span>
                </div>
                <div className="font-body text-label-md text-light-on-surface">{f.title}</div>
                <div className="font-mono text-mono-sm text-light-on-surface-variant break-all">
                  {f.affectedUrl}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </article>
  );
};
