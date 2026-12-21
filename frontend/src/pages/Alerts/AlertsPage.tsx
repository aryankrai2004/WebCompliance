import React, { useMemo, useState } from 'react';
import { BellRing, Check, CheckCircle2, History, RotateCcw, Trash2 } from 'lucide-react';
import { Link } from 'react-router-dom';
import { ROUTES } from '../../constants/routes';
import { useAppState } from '../../context/AppStateContext';
import { useDebounce } from '../../hooks/useDebounce';
import { useDocumentTitle } from '../../hooks/useDocumentTitle';
import { useRecordSearch } from '../../hooks/useRecordSearch';
import type { SecurityAlert } from '../../types/compliance';
import { ConfirmationDialog } from '../../components/common/ConfirmationDialog';
import { DataTable, type DataTableColumn } from '../../components/common/DataTable';
import { DetailsDrawer } from '../../components/common/DetailsDrawer';
import { EmptyState } from '../../components/common/EmptyState';
import { FilterDropdown } from '../../components/common/FilterDropdown';
import { MetricCard } from '../../components/common/MetricCard';
import { PageHeader } from '../../components/common/PageHeader';
import { Pagination } from '../../components/common/Pagination';
import { SearchBar } from '../../components/common/SearchBar';
import { SeverityBadge } from '../../components/common/SeverityBadge';

const PAGE_SIZE = 10;
const SEVERITY_ORDER: Record<string, number> = { Critical: 0, High: 1, Medium: 2, Low: 3 };

export const AlertsPage: React.FC = () => {
  useDocumentTitle('Security Alerts');
  const {
    alerts,
    projects,
    openAlertsCount,
    unreadAlertsCount,
    acknowledgeAlert,
    setAlertInProgress,
    resolveAlert,
    dismissAlert,
    reopenAlert,
    markAllAlertsRead,
    clearAlerts,
  } = useAppState();

  const [search, setSearch] = useState('');
  const debouncedSearch = useDebounce(search, 180);
  const historySearch = useDebounce(search, 600);
  useRecordSearch(historySearch, 'alerts');
  const [severityFilter, setSeverityFilter] = useState('ALL');
  const [statusFilter, setStatusFilter] = useState('ALL');
  const [frameworkFilter, setFrameworkFilter] = useState('ALL');
  const [projectFilter, setProjectFilter] = useState('ALL');
  const [dateFrom, setDateFrom] = useState('');
  const [dateTo, setDateTo] = useState('');
  const [sortBy, setSortBy] = useState<'newest' | 'oldest' | 'severity'>('newest');
  const [page, setPage] = useState(1);
  const [selectedAlertId, setSelectedAlertId] = useState<string | null>(null);
  const [actionNote, setActionNote] = useState('');
  const [busyId, setBusyId] = useState<string | null>(null);
  const [confirmClearOpen, setConfirmClearOpen] = useState(false);

  const filteredAlerts = useMemo(() => {
    const q = debouncedSearch.trim().toLowerCase();
    const list = alerts.filter((a) => {
      if (severityFilter !== 'ALL' && a.severity !== severityFilter) return false;
      if (statusFilter !== 'ALL' && a.status !== statusFilter) return false;
      if (frameworkFilter !== 'ALL' && a.framework !== frameworkFilter) return false;
      if (projectFilter !== 'ALL' && a.projectId !== projectFilter) return false;
      const dayStr = a.createdAt.slice(0, 10);
      if (dateFrom && dayStr < dateFrom) return false;
      if (dateTo && dayStr > dateTo) return false;
      if (
        q &&
        !a.title.toLowerCase().includes(q) &&
        !a.description.toLowerCase().includes(q) &&
        !a.relatedResource.toLowerCase().includes(q) &&
        !a.controlId.toLowerCase().includes(q)
      ) {
        return false;
      }
      return true;
    });
    return [...list].sort((a, b) => {
      if (sortBy === 'oldest') return a.createdAt.localeCompare(b.createdAt);
      if (sortBy === 'severity') {
        const diff = (SEVERITY_ORDER[a.severity] ?? 9) - (SEVERITY_ORDER[b.severity] ?? 9);
        return diff !== 0 ? diff : b.createdAt.localeCompare(a.createdAt);
      }
      return b.createdAt.localeCompare(a.createdAt);
    });
  }, [
    alerts,
    debouncedSearch,
    severityFilter,
    statusFilter,
    frameworkFilter,
    projectFilter,
    dateFrom,
    dateTo,
    sortBy,
  ]);

  const totalPages = Math.max(1, Math.ceil(filteredAlerts.length / PAGE_SIZE));
  const safePage = Math.min(page, totalPages);
  const paginatedAlerts = filteredAlerts.slice((safePage - 1) * PAGE_SIZE, safePage * PAGE_SIZE);

  const selectedAlert = useMemo(
    () => alerts.find((a) => a.id === selectedAlertId) ?? null,
    [alerts, selectedAlertId],
  );

  const handleTransition = async (
    alertId: string,
    action: 'ack' | 'in_progress' | 'resolve' | 'dismiss' | 'reopen',
  ) => {
    setBusyId(alertId);
    try {
      if (action === 'ack') await acknowledgeAlert(alertId, actionNote);
      else if (action === 'in_progress') await setAlertInProgress(alertId, actionNote);
      else if (action === 'resolve') await resolveAlert(alertId, actionNote);
      else if (action === 'dismiss') await dismissAlert(alertId, actionNote);
      else await reopenAlert(alertId, actionNote);
      setActionNote('');
    } finally {
      setBusyId(null);
    }
  };

  const statusBadgeClass = (st: SecurityAlert['status']) => {
    if (st === 'OPEN') return 'bg-light-error-container text-light-on-error-container';
    if (st === 'ACKNOWLEDGED' || st === 'IN_PROGRESS') {
      return 'bg-warning-container text-on-warning-container';
    }
    if (st === 'DISMISSED') return 'bg-light-surface-container text-light-on-surface-variant';
    return 'bg-success-container text-on-success-container';
  };

  const columns: Array<DataTableColumn<SecurityAlert>> = [
    {
      key: 'id',
      header: 'Alert',
      render: (row) => (
        <div className="flex flex-col gap-0.5">
          <div className="flex items-center gap-1.5">
            <span className="font-mono text-mono-sm font-bold text-light-tertiary">{row.id}</span>
            {(row.occurrenceCount ?? 1) > 1 ? (
              <span className="px-1.5 py-0.5 rounded bg-light-surface-container font-mono text-[11px] text-light-on-surface-variant">
                x{row.occurrenceCount}
              </span>
            ) : null}
          </div>
          <span className="font-body text-body-sm text-light-on-surface-variant">
            {row.framework} · {row.category}
          </span>
        </div>
      ),
    },
    {
      key: 'title',
      header: 'Issue & Resource',
      render: (row) => (
        <div className="flex flex-col gap-0.5">
          <span className="font-body text-label-md text-light-on-surface">{row.title}</span>
          <span className="font-mono text-mono-sm text-light-on-surface-variant truncate max-w-md">
            {row.relatedResource}
          </span>
        </div>
      ),
    },
    {
      key: 'severity',
      header: 'Severity',
      render: (row) => <SeverityBadge severity={row.severity} />,
    },
    {
      key: 'status',
      header: 'Status',
      render: (row) => (
        <span
          className={`inline-flex px-2 py-0.5 rounded-full font-body text-label-sm ${statusBadgeClass(row.status)}`}
        >
          {row.status}
        </span>
      ),
    },
    {
      key: 'createdAt',
      header: 'Triggered',
      render: (row) => (
        <span className="font-mono text-mono-sm tabular-nums text-light-on-surface-variant">
          {row.createdAt}
        </span>
      ),
    },
    {
      key: 'actions',
      header: 'Actions',
      align: 'right',
      render: (row) => (
        <div
          className="inline-flex items-center gap-gutter-xs"
          onClick={(e) => e.stopPropagation()}
        >
          {row.status === 'OPEN' ? (
            <button
              type="button"
              disabled={busyId === row.id}
              onClick={() => void handleTransition(row.id, 'ack')}
              className="px-2 py-1 rounded border border-light-outline-variant bg-light-surface-container-lowest font-body text-label-sm text-light-on-surface hover:bg-light-surface-container"
            >
              Acknowledge
            </button>
          ) : null}
          {row.status === 'OPEN' || row.status === 'ACKNOWLEDGED' ? (
            <button
              type="button"
              disabled={busyId === row.id}
              onClick={() => void handleTransition(row.id, 'in_progress')}
              className="px-2 py-1 rounded border border-light-outline-variant bg-light-surface-container-lowest font-body text-label-sm text-light-on-surface hover:bg-light-surface-container"
            >
              In Progress
            </button>
          ) : null}
          {row.status !== 'RESOLVED' && row.status !== 'DISMISSED' ? (
            <>
              <button
                type="button"
                disabled={busyId === row.id}
                onClick={() => void handleTransition(row.id, 'resolve')}
                className="px-2 py-1 rounded bg-light-secondary text-light-on-secondary font-body text-label-sm hover:bg-light-secondary/90"
              >
                Resolve
              </button>
              <button
                type="button"
                disabled={busyId === row.id}
                onClick={() => void handleTransition(row.id, 'dismiss')}
                className="px-2 py-1 rounded border border-light-outline-variant font-body text-label-sm text-light-on-surface-variant hover:bg-light-surface-container"
              >
                Dismiss
              </button>
            </>
          ) : (
            <button
              type="button"
              disabled={busyId === row.id}
              onClick={() => void handleTransition(row.id, 'reopen')}
              className="px-2 py-1 rounded border border-light-outline-variant font-body text-label-sm text-light-on-surface hover:bg-light-surface-container"
            >
              Reopen
            </button>
          )}
        </div>
      ),
    },
  ];

  return (
    <div className="flex flex-col gap-gutter-lg">
      <PageHeader
        title="Security & Compliance Alerts"
        subtitle="Automatically triggered alerts for Critical/High/Medium findings, core safeguard failures, and unexpected scan errors."
        actions={
          <div className="flex flex-wrap items-center gap-gutter-sm">
            {unreadAlertsCount > 0 ? (
              <button
                type="button"
                onClick={() => void markAllAlertsRead()}
                className="inline-flex items-center gap-gutter-xs px-gutter-md py-gutter-sm rounded border border-light-outline-variant bg-light-surface-container-lowest text-light-on-surface font-body text-label-lg hover:bg-light-surface-container"
              >
                <Check className="w-4 h-4 text-light-secondary" aria-hidden="true" />
                <span>Mark All Read</span>
              </button>
            ) : null}
            {alerts.length > 0 ? (
              <button
                type="button"
                onClick={() => setConfirmClearOpen(true)}
                className="inline-flex items-center gap-gutter-xs px-gutter-md py-gutter-sm rounded border border-light-error/40 bg-light-surface-container-lowest text-light-error font-body text-label-lg hover:bg-light-error-container/30"
              >
                <Trash2 className="w-4 h-4" aria-hidden="true" />
                <span>Clear Alerts</span>
              </button>
            ) : null}
          </div>
        }
      />

      <section className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-gutter-lg">
        <MetricCard
          label="Active Alerts"
          value={String(openAlertsCount)}
          helperText="Open, Acknowledged, or In Progress"
          valueClassName="text-light-error"
          icon={<BellRing className="w-5 h-5 text-light-error" />}
        />
        <MetricCard
          label="Unread Alerts"
          value={String(unreadAlertsCount)}
          helperText="New or escalated since last review"
          icon={<Check className="w-5 h-5 text-light-tertiary" />}
        />
        <MetricCard
          label="Critical / High Alerts"
          value={String(
            alerts.filter((a) => a.severity === 'Critical' || a.severity === 'High').length,
          )}
          helperText="High-priority security or privacy escalations"
          icon={<BellRing className="w-5 h-5 text-light-primary" />}
        />
        <MetricCard
          label="Resolved / Dismissed"
          value={String(
            alerts.filter((a) => a.status === 'RESOLVED' || a.status === 'DISMISSED').length,
          )}
          helperText="Closed and tracked for retest regression"
          icon={<CheckCircle2 className="w-5 h-5 text-success" />}
        />
      </section>

      <section className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-gutter-md flex flex-wrap items-end gap-gutter-md">
        <div className="flex-1 min-w-[220px]">
          <SearchBar
            value={search}
            onChange={(val) => {
              setSearch(val);
              setPage(1);
            }}
            placeholder="Search alerts by title, control ID, or URL..."
            ariaLabel="Search alerts"
          />
        </div>
        <FilterDropdown
          label="Framework"
          value={frameworkFilter}
          onChange={(val) => {
            setFrameworkFilter(val);
            setPage(1);
          }}
          options={[
            { value: 'ALL', label: 'All Frameworks' },
            { value: 'HIPAA', label: 'HIPAA' },
            { value: 'GDPR', label: 'GDPR' },
            { value: 'SECURITY', label: 'Security' },
          ]}
        />
        <FilterDropdown
          label="Severity"
          value={severityFilter}
          onChange={(val) => {
            setSeverityFilter(val);
            setPage(1);
          }}
          options={[
            { value: 'ALL', label: 'All Severities' },
            { value: 'Critical', label: 'Critical' },
            { value: 'High', label: 'High' },
            { value: 'Medium', label: 'Medium' },
            { value: 'Low', label: 'Low' },
          ]}
        />
        <FilterDropdown
          label="Status"
          value={statusFilter}
          onChange={(val) => {
            setStatusFilter(val);
            setPage(1);
          }}
          options={[
            { value: 'ALL', label: 'All Statuses' },
            { value: 'OPEN', label: 'Open' },
            { value: 'ACKNOWLEDGED', label: 'Acknowledged' },
            { value: 'IN_PROGRESS', label: 'In Progress' },
            { value: 'RESOLVED', label: 'Resolved' },
            { value: 'DISMISSED', label: 'Dismissed' },
          ]}
        />
        <FilterDropdown
          label="Project"
          value={projectFilter}
          onChange={(val) => {
            setProjectFilter(val);
            setPage(1);
          }}
          options={[
            { value: 'ALL', label: 'All Projects' },
            ...projects.map((p) => ({ value: p.id, label: p.name })),
          ]}
        />
        <FilterDropdown
          label="Sort"
          value={sortBy}
          onChange={(val) => setSortBy(val as 'newest' | 'oldest' | 'severity')}
          options={[
            { value: 'newest', label: 'Newest First' },
            { value: 'severity', label: 'Highest Severity' },
            { value: 'oldest', label: 'Oldest First' },
          ]}
        />
        <label className="flex flex-col gap-1 font-body text-label-sm text-light-on-surface-variant">
          <span>From</span>
          <input
            type="date"
            value={dateFrom}
            onChange={(e) => {
              setDateFrom(e.target.value);
              setPage(1);
            }}
            className="px-gutter-sm py-1.5 rounded border border-light-outline-variant bg-light-surface-container-lowest font-mono text-mono-sm text-light-on-surface"
          />
        </label>
        <label className="flex flex-col gap-1 font-body text-label-sm text-light-on-surface-variant">
          <span>To</span>
          <input
            type="date"
            value={dateTo}
            onChange={(e) => {
              setDateTo(e.target.value);
              setPage(1);
            }}
            className="px-gutter-sm py-1.5 rounded border border-light-outline-variant bg-light-surface-container-lowest font-mono text-mono-sm text-light-on-surface"
          />
        </label>
      </section>

      {filteredAlerts.length === 0 ? (
        <EmptyState
          title="No Alerts Matching Filter"
          description="Alerts are generated automatically whenever a scan detects Critical/High findings, core HIPAA/GDPR control failures, recurring regressions, or unexpected scan failures."
          icon={<BellRing className="w-5 h-5" />}
        />
      ) : (
        <DataTable
          columns={columns}
          data={paginatedAlerts}
          rowKey={(row) => row.id}
          onRowClick={(row) => setSelectedAlertId(row.id)}
          footer={
            <Pagination
              currentPage={safePage}
              totalPages={totalPages}
              totalItems={filteredAlerts.length}
              pageSize={PAGE_SIZE}
              onPageChange={setPage}
            />
          }
        />
      )}

      <DetailsDrawer
        open={Boolean(selectedAlert)}
        onClose={() => setSelectedAlertId(null)}
        title={selectedAlert?.title ?? ''}
        subtitle={
          selectedAlert
            ? `${selectedAlert.id} · ${selectedAlert.framework} · ${selectedAlert.controlId}`
            : ''
        }
        headerBadge={
          selectedAlert ? (
            <div className="flex items-center gap-1.5">
              <SeverityBadge severity={selectedAlert.severity} />
              <span
                className={`px-2 py-0.5 rounded-full font-body text-label-sm ${statusBadgeClass(selectedAlert.status)}`}
              >
                {selectedAlert.status}
              </span>
            </div>
          ) : null
        }
      >
        {selectedAlert ? (
          <div className="flex flex-col gap-gutter-md">
            <div className="p-gutter-md rounded bg-light-surface-container-low border border-border-subtle flex flex-col gap-1">
              <div className="font-body text-label-sm text-light-on-surface-variant">
                Affected Resource &amp; Scan
              </div>
              <div className="font-mono text-mono-sm break-all text-light-on-surface">
                {selectedAlert.relatedResource}
              </div>
              <div className="font-mono text-mono-sm text-light-on-surface-variant flex flex-wrap items-center gap-3">
                <span>
                  Scan: {selectedAlert.scanId || 'N/A'} · Finding: {selectedAlert.findingId || 'N/A'}
                </span>
                {selectedAlert.scanId ? (
                  <Link
                    to={`${ROUTES.FINDINGS}?scanId=${encodeURIComponent(selectedAlert.scanId)}`}
                    className="font-body text-label-sm text-light-secondary hover:underline"
                  >
                    Open Related Finding
                  </Link>
                ) : null}
              </div>
            </div>

            <div>
              <h3 className="font-headline text-headline-sm text-light-on-surface">Alert Details</h3>
              <p className="font-body text-body-md text-light-on-surface-variant mt-1">
                {selectedAlert.description}
              </p>
            </div>

            <div className="flex flex-col gap-gutter-xs border-t border-border-subtle pt-gutter-md">
              <label className="font-body text-label-sm text-light-on-surface">
                Reviewer Action Note (Optional)
                <input
                  type="text"
                  value={actionNote}
                  onChange={(e) => setActionNote(e.target.value)}
                  placeholder="Document remediation verification or acknowledgment reason..."
                  className="mt-1 w-full px-gutter-sm py-gutter-xs rounded border border-light-outline-variant bg-light-surface-container-lowest font-body text-body-sm"
                />
              </label>
              <div className="flex flex-wrap gap-gutter-sm pt-1">
                {selectedAlert.status === 'OPEN' ? (
                  <button
                    type="button"
                    disabled={busyId === selectedAlert.id}
                    onClick={() => void handleTransition(selectedAlert.id, 'ack')}
                    className="px-gutter-md py-gutter-xs rounded border border-light-outline-variant bg-light-surface-container-lowest font-body text-label-md hover:bg-light-surface-container"
                  >
                    Acknowledge Alert
                  </button>
                ) : null}
                {selectedAlert.status === 'OPEN' || selectedAlert.status === 'ACKNOWLEDGED' ? (
                  <button
                    type="button"
                    disabled={busyId === selectedAlert.id}
                    onClick={() => void handleTransition(selectedAlert.id, 'in_progress')}
                    className="px-gutter-md py-gutter-xs rounded border border-light-outline-variant bg-light-surface-container-lowest font-body text-label-md hover:bg-light-surface-container"
                  >
                    Mark In Progress
                  </button>
                ) : null}
                {selectedAlert.status !== 'RESOLVED' && selectedAlert.status !== 'DISMISSED' ? (
                  <>
                    <button
                      type="button"
                      disabled={busyId === selectedAlert.id}
                      onClick={() => void handleTransition(selectedAlert.id, 'resolve')}
                      className="px-gutter-md py-gutter-xs rounded bg-light-secondary text-light-on-secondary font-body text-label-md hover:bg-light-secondary/90"
                    >
                      Mark as Resolved
                    </button>
                    <button
                      type="button"
                      disabled={busyId === selectedAlert.id}
                      onClick={() => void handleTransition(selectedAlert.id, 'dismiss')}
                      className="px-gutter-md py-gutter-xs rounded border border-light-outline-variant font-body text-label-md hover:bg-light-surface-container"
                    >
                      Dismiss Alert
                    </button>
                  </>
                ) : (
                  <button
                    type="button"
                    disabled={busyId === selectedAlert.id}
                    onClick={() => void handleTransition(selectedAlert.id, 'reopen')}
                    className="inline-flex items-center gap-1 px-gutter-md py-gutter-xs rounded border border-light-outline-variant font-body text-label-md hover:bg-light-surface-container"
                  >
                    <RotateCcw className="w-3.5 h-3.5" aria-hidden="true" />
                    <span>Reopen Alert</span>
                  </button>
                )}
              </div>
            </div>

            <div className="border-t border-border-subtle pt-gutter-md flex flex-col gap-gutter-xs">
              <div className="flex items-center gap-1.5">
                <History className="w-4 h-4 text-light-tertiary" aria-hidden="true" />
                <h3 className="font-headline text-headline-sm text-light-on-surface">
                  Alert History ({selectedAlert.history.length})
                </h3>
              </div>
              <ul className="flex flex-col gap-1">
                {selectedAlert.history.map((item, idx) => (
                  <li
                    key={`${item.timestamp}-${idx}`}
                    className="p-gutter-xs px-gutter-sm rounded bg-light-surface-container-low border border-border-subtle font-body text-body-sm flex items-center justify-between gap-2"
                  >
                    <span>
                      <strong className="font-mono text-mono-sm">{item.action}</strong> ({item.actor}):{' '}
                      {item.note}
                    </span>
                    <span className="font-mono text-mono-sm text-light-on-surface-variant shrink-0">
                      {item.timestamp}
                    </span>
                  </li>
                ))}
              </ul>
            </div>
          </div>
        ) : null}
      </DetailsDrawer>

      <ConfirmationDialog
        open={confirmClearOpen}
        title="Clear All Alerts"
        description="Remove all security alert records belonging to your account? Underlying findings and scan history remain intact."
        confirmLabel="Clear All Alerts"
        tone="danger"
        onCancel={() => setConfirmClearOpen(false)}
        onConfirm={() => {
          void clearAlerts().then(() => {
            setSelectedAlertId(null);
            setConfirmClearOpen(false);
          });
        }}
      />
    </div>
  );
};
