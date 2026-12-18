import React, { useState } from 'react';
import {
  AlertOctagon,
  BellRing,
  FileText,
  Gavel,
  Globe,
  Radar,
  RefreshCw,
  ShieldCheck,
  ClipboardCheck,
} from 'lucide-react';
import { Link, useNavigate } from 'react-router-dom';
import { ROUTES } from '../../constants/routes';
import { useAppState } from '../../context/AppStateContext';
import { useDocumentTitle } from '../../hooks/useDocumentTitle';
import { formatNumber } from '../../utils/formatters';
import { DataTable, type DataTableColumn } from '../../components/common/DataTable';
import { ErrorState } from '../../components/common/ErrorState';
import { IllustrativeNotice } from '../../components/common/IllustrativeNotice';
import { LoadingState } from '../../components/common/LoadingState';
import { MetricCard } from '../../components/common/MetricCard';
import { PageHeader } from '../../components/common/PageHeader';
import { StatusBadge } from '../../components/common/StatusBadge';
import { AssessmentCharts } from '../../components/dashboard/AssessmentCharts';
import { FrameworkSummaryPanel } from '../../components/dashboard/FrameworkSummaryPanel';
import { RecentActivityCard } from '../../components/dashboard/RecentActivityCard';
import type { ScanRecord } from '../../types/compliance';

export const DashboardPage: React.FC = () => {
  useDocumentTitle('Compliance Overview');
  const navigate = useNavigate();
  const {
    isLoading,
    errorMessage,
    reloadAll,
    scans,
    projects,
    dashboardMetrics,
    totalHipaaChecksEvaluated,
    totalGdprChecksEvaluated,
    manualReviewCount,
    hipaaSummary,
    gdprSummary,
    activity7d,
    recentActivity,
    findings,
    openFindingsCount,
    openAlertsCount,
    alerts,
  } = useAppState();

  const [daysFilter, setDaysFilter] = useState<'7' | '30' | '90' | 'all'>('all');
  const [projectFilter, setProjectFilter] = useState<string>('ALL');

  const handleFilterChange = (nextDays: '7' | '30' | '90' | 'all', nextProj: string) => {
    setDaysFilter(nextDays);
    setProjectFilter(nextProj);
    void reloadAll({
      days: nextDays === 'all' ? undefined : Number(nextDays),
      projectId: nextProj === 'ALL' ? undefined : nextProj,
    });
  };

  if (isLoading) {
    return <LoadingState />;
  }

  if (errorMessage) {
    return <ErrorState message={errorMessage} onRetry={() => void reloadAll()} />;
  }

  const recentColumns: Array<DataTableColumn<ScanRecord>> = [
    {
      key: 'domain',
      header: 'Website',
      render: (row) => (
        <span className="font-mono text-mono-md text-light-on-surface">{row.domain}</span>
      ),
    },
    {
      key: 'completedAt',
      header: 'Scan Date',
      render: (row) => (
        <span className="font-mono text-mono-sm text-light-on-surface-variant tabular-nums">
          {row.completedAt}
        </span>
      ),
    },
    {
      key: 'hipaaStatus',
      header: 'HIPAA Status',
      render: (row) => <StatusBadge status={row.hipaaStatus} compact />,
    },
    {
      key: 'gdprStatus',
      header: 'GDPR Status',
      render: (row) => <StatusBadge status={row.gdprStatus} compact />,
    },
    {
      key: 'findingsCount',
      header: 'Findings',
      render: (row) => (
        <span className="font-body text-body-md tabular-nums">
          {row.findingsCount} open
        </span>
      ),
    },
    {
      key: 'action',
      header: 'Action',
      align: 'right',
      render: (row) => (
        <button
          type="button"
          onClick={() => navigate(`${ROUTES.REPORTS}?scanId=${encodeURIComponent(row.id)}`)}
          className="font-body text-label-md text-light-secondary hover:underline"
        >
          View Report
        </button>
      ),
    },
  ];

  return (
    <div className="flex flex-col gap-gutter-lg">
      <PageHeader
        title="Compliance Overview"
        subtitle="Monitor website compliance assessments across HIPAA and GDPR."
        actions={
          <>
            <button
              type="button"
              onClick={() => void reloadAll()}
              className="inline-flex items-center gap-gutter-xs px-gutter-sm py-gutter-sm rounded border border-light-outline-variant bg-light-surface-container-lowest text-light-on-surface font-body text-label-md hover:bg-light-surface-container"
            >
              <RefreshCw className="w-4 h-4 text-light-secondary" aria-hidden="true" />
              <span>Refresh</span>
            </button>
            <Link
              to={ROUTES.ALERTS}
              className="inline-flex items-center gap-gutter-xs px-gutter-md py-gutter-sm rounded border border-light-outline-variant bg-light-surface-container-lowest text-light-on-surface font-body text-label-lg hover:bg-light-surface-container transition-colors duration-state-change"
            >
              <BellRing className="w-4 h-4 text-light-error" aria-hidden="true" />
              <span>Alerts ({openAlertsCount})</span>
            </Link>
            <Link
              to={ROUTES.FINDINGS}
              className="inline-flex items-center gap-gutter-xs px-gutter-md py-gutter-sm rounded border border-light-outline-variant bg-light-surface-container-lowest text-light-on-surface font-body text-label-lg hover:bg-light-surface-container transition-colors duration-state-change"
            >
              <ClipboardCheck className="w-4 h-4 text-light-secondary" aria-hidden="true" />
              <span>Review Findings</span>
            </Link>
            <Link
              to={ROUTES.REPORTS}
              className="inline-flex items-center gap-gutter-xs px-gutter-md py-gutter-sm rounded border border-light-outline-variant bg-light-surface-container-lowest text-light-on-surface font-body text-label-lg hover:bg-light-surface-container transition-colors duration-state-change"
            >
              <FileText className="w-4 h-4 text-light-tertiary" aria-hidden="true" />
              <span>Reports</span>
            </Link>
            <Link
              to={ROUTES.NEW_SCAN}
              className="inline-flex items-center gap-gutter-sm px-gutter-md py-gutter-sm bg-light-primary text-light-on-primary rounded font-body text-label-lg hover:bg-light-primary-container transition-colors duration-state-change"
            >
              <Radar className="w-4 h-4" aria-hidden="true" />
              <span>Start New Scan</span>
            </Link>
          </>
        }
      />

      <IllustrativeNotice />

      {/* Date Range & Project Dashboard Filter */}
      <section className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md px-gutter-md py-gutter-sm flex flex-wrap items-center justify-between gap-gutter-md">
        <div className="flex flex-wrap items-center gap-gutter-sm">
          <span className="font-body text-label-md text-light-on-surface-variant">Time Range:</span>
          {(['7', '30', '90', 'all'] as const).map((opt) => (
            <button
              key={opt}
              type="button"
              onClick={() => handleFilterChange(opt, projectFilter)}
              className={`px-gutter-sm py-1 rounded font-body text-label-sm ${
                daysFilter === opt
                  ? 'bg-light-primary text-light-on-primary'
                  : 'bg-light-surface-container-low text-light-on-surface-variant hover:text-light-on-surface'
              }`}
            >
              {opt === 'all' ? 'All Time' : `Last ${opt}d`}
            </button>
          ))}
        </div>
        <div className="flex items-center gap-gutter-sm">
          <label className="font-body text-label-md text-light-on-surface-variant">
            Project:
            <select
              value={projectFilter}
              onChange={(e) => handleFilterChange(daysFilter, e.target.value)}
              className="ml-2 px-gutter-sm py-1 rounded border border-light-outline-variant bg-light-surface-container-lowest font-body text-body-sm text-light-on-surface"
            >
              <option value="ALL">All Projects</option>
              {projects.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.name}
                </option>
              ))}
            </select>
          </label>
        </div>
      </section>

      {/* Summary Metric Cards */}
      <section
        aria-label="Summary Metrics"
        className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-gutter-lg items-stretch"
      >
        <MetricCard
          label="Projects & Scans"
          value={`${formatNumber(dashboardMetrics?.totalProjects ?? projects.length)} / ${formatNumber(dashboardMetrics?.totalScans ?? scans.length)}`}
          helperText={`Completed: ${dashboardMetrics?.completedScans ?? 0} • Running: ${dashboardMetrics?.runningScans ?? 0} • Failed: ${dashboardMetrics?.failedScans ?? 0}`}
          icon={<Globe className="w-5 h-5 text-light-secondary" />}
        />
        <MetricCard
          label="HIPAA Controls Evaluated"
          value={formatNumber(totalHipaaChecksEvaluated)}
          helperText={`Auto: ${hipaaSummary?.automatedCoveragePercent ?? 0}% • Manual: ${hipaaSummary?.manualCoveragePercent ?? 0}%`}
          icon={<ShieldCheck className="w-5 h-5 text-light-tertiary" />}
        />
        <MetricCard
          label="GDPR Controls Evaluated"
          value={formatNumber(totalGdprChecksEvaluated)}
          helperText={`Auto: ${gdprSummary?.automatedCoveragePercent ?? 0}% • Manual: ${gdprSummary?.manualCoveragePercent ?? 0}%`}
          icon={<Gavel className="w-5 h-5 text-light-secondary" />}
        />
        <MetricCard
          label="Open Findings / Review"
          value={`${formatNumber(dashboardMetrics?.openFindings ?? openFindingsCount)} / ${formatNumber(manualReviewCount)}`}
          helperText={`Crit: ${dashboardMetrics?.criticalFindings ?? findings.filter((f) => f.severity === 'Critical' && f.lifecycleStatus !== 'Resolved').length} • High: ${dashboardMetrics?.highFindings ?? 0} • Med: ${dashboardMetrics?.mediumFindings ?? 0} • Resolved: ${dashboardMetrics?.resolvedFindings ?? 0}`}
          valueClassName="text-light-error"
          icon={<AlertOctagon className="w-5 h-5 text-light-error" />}
        />
      </section>

      {/* Recent Security Alerts & Project Activity */}
      <section className="grid grid-cols-1 lg:grid-cols-2 gap-gutter-lg">
        <article className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-gutter-lg flex flex-col gap-gutter-sm">
          <div className="flex items-center justify-between">
            <h2 className="font-headline text-headline-sm text-light-on-surface">
              Recent Security Alerts ({openAlertsCount} open)
            </h2>
            <Link to={ROUTES.ALERTS} className="font-body text-label-md text-light-secondary hover:underline">
              Manage alerts
            </Link>
          </div>
          {(dashboardMetrics?.recentAlerts?.length ?? alerts.length) === 0 ? (
            <p className="font-body text-body-sm text-light-on-surface-variant">
              No active security alerts triggered yet. Alerts automatically appear for Critical/High findings, core safeguard failures, or scan errors.
            </p>
          ) : (
            <ul className="flex flex-col gap-gutter-xs">
              {(dashboardMetrics?.recentAlerts?.length ? dashboardMetrics.recentAlerts : alerts)
                .slice(0, 4)
                .map((a) => (
                  <li
                    key={a.id}
                    className="p-gutter-sm rounded bg-light-surface-container-low border border-border-subtle flex items-center justify-between gap-2"
                  >
                    <div className="min-w-0">
                      <div className="font-body text-label-md text-light-on-surface truncate">
                        {a.title}
                      </div>
                      <div className="font-mono text-mono-sm text-light-on-surface-variant truncate">
                        {a.severity} · {a.status} · {a.relatedResource}
                      </div>
                    </div>
                    <span className="font-mono text-mono-sm text-light-on-surface-variant shrink-0">
                      {a.createdAt}
                    </span>
                  </li>
                ))}
            </ul>
          )}
        </article>

        <article className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-gutter-lg flex flex-col gap-gutter-sm">
          <div className="flex items-center justify-between">
            <h2 className="font-headline text-headline-sm text-light-on-surface">
              Project &amp; Framework Breakdown
            </h2>
            <Link to={ROUTES.PROJECTS} className="font-body text-label-md text-light-secondary hover:underline">
              Manage projects
            </Link>
          </div>
          <div className="font-body text-body-sm text-light-on-surface-variant">
            Findings by Framework — HIPAA:{' '}
            <strong className="font-mono text-light-tertiary">
              {dashboardMetrics?.findingsByFramework?.HIPAA ?? findings.filter((f) => f.framework === 'HIPAA').length}
            </strong>{' '}
            • GDPR:{' '}
            <strong className="font-mono text-light-secondary">
              {dashboardMetrics?.findingsByFramework?.GDPR ?? findings.filter((f) => f.framework === 'GDPR').length}
            </strong>
          </div>
          {(dashboardMetrics?.projectActivity?.length ?? 0) === 0 ? (
            <p className="font-body text-body-sm text-light-on-surface-variant">
              No project scan activity recorded in selected window.
            </p>
          ) : (
            <ul className="flex flex-col gap-gutter-xs">
              {dashboardMetrics!.projectActivity.slice(0, 4).map((pa) => (
                <li
                  key={pa.projectId}
                  className="px-gutter-sm py-gutter-xs rounded bg-light-surface-container-low border border-border-subtle flex items-center justify-between font-body text-body-sm"
                >
                  <span className="font-bold text-light-on-surface">{pa.projectName}</span>
                  <span className="font-mono text-mono-sm text-light-on-surface-variant">
                    {pa.scansCount} scan(s) · {pa.findingsCount} finding(s)
                  </span>
                </li>
              ))}
            </ul>
          )}
        </article>
      </section>

      {/* Framework Summaries */}
      {hipaaSummary && gdprSummary ? (
        <section
          aria-label="Framework Summaries"
          className="grid grid-cols-1 lg:grid-cols-2 gap-gutter-lg items-stretch"
        >
          <FrameworkSummaryPanel summary={hipaaSummary} />
          <FrameworkSummaryPanel summary={gdprSummary} />
        </section>
      ) : null}

      {/* Recharts Analytics */}
      <AssessmentCharts scans={scans} findings={findings} activity7d={activity7d} />

      {/* Recent Scans & Activity Feed */}
      <section className="grid grid-cols-1 xl:grid-cols-3 gap-gutter-lg items-start">
        <div className="xl:col-span-2 flex flex-col gap-gutter-sm">
          <div className="flex items-center justify-between">
            <h2 className="font-headline text-headline-md text-light-on-surface">
              Recent Scans
            </h2>
            <Link
              to={ROUTES.SCAN_HISTORY}
              className="font-body text-label-md text-light-secondary hover:underline"
            >
              View all scans
            </Link>
          </div>
          <DataTable
            columns={recentColumns}
            data={scans.slice(0, 5)}
            rowKey={(row) => row.id}
          />
        </div>

        <aside className="flex flex-col gap-gutter-sm">
          <h2 className="font-headline text-headline-md text-light-on-surface">
            Recent Activity
          </h2>
          <RecentActivityCard items={recentActivity} />
        </aside>
      </section>
    </div>
  );
};
