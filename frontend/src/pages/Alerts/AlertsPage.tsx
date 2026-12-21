import React, { useMemo, useState } from 'react';
import { BellRing, Check, CheckCircle2, History, RotateCcw } from 'lucide-react';
import { useAppState } from '../../context/AppStateContext';
import { useDebounce } from '../../hooks/useDebounce';
import { useDocumentTitle } from '../../hooks/useDocumentTitle';
import { useRecordSearch } from '../../hooks/useRecordSearch';
import type { SecurityAlert } from '../../types/compliance';
import { DataTable, type DataTableColumn } from '../../components/common/DataTable';
import { DetailsDrawer } from '../../components/common/DetailsDrawer';
import { EmptyState } from '../../components/common/EmptyState';
import { FilterDropdown } from '../../components/common/FilterDropdown';
import { MetricCard } from '../../components/common/MetricCard';
import { PageHeader } from '../../components/common/PageHeader';
import { SearchBar } from '../../components/common/SearchBar';
import { SeverityBadge } from '../../components/common/SeverityBadge';

export const AlertsPage: React.FC = () => {
  useDocumentTitle('Security Alerts');
  const {
    alerts,
    projects,
    openAlertsCount,
    unreadAlertsCount,
    acknowledgeAlert,
    resolveAlert,
    reopenAlert,
  } = useAppState();

  const [search, setSearch] = useState('');
  const debouncedSearch = useDebounce(search, 180);
  const historySearch = useDebounce(search, 600);
  useRecordSearch(historySearch, 'alerts');
  const [severityFilter, setSeverityFilter] = useState('ALL');
  const [statusFilter, setStatusFilter] = useState('ALL');
  const [projectFilter, setProjectFilter] = useState('ALL');
  const [selectedAlertId, setSelectedAlertId] = useState<string | null>(null);
  const [actionNote, setActionNote] = useState('');
  const [busyId, setBusyId] = useState<string | null>(null);

  const filteredAlerts = useMemo(() => {
    const q = debouncedSearch.trim().toLowerCase();
    return alerts.filter((a) => {
      if (severityFilter !== 'ALL' && a.severity !== severityFilter) return false;
      if (statusFilter !== 'ALL' && a.status !== statusFilter) return false;
      if (projectFilter !== 'ALL' && a.projectId !== projectFilter) return false;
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
  }, [alerts, debouncedSearch, severityFilter, statusFilter, projectFilter]);

  const selectedAlert = useMemo(
    () => alerts.find((a) => a.id === selectedAlertId) ?? null,
    [alerts, selectedAlertId],
  );

  const handleTransition = async (
    alertId: string,
    action: 'ack' | 'resolve' | 'reopen',
  ) => {
    setBusyId(alertId);
    try {
      if (action === 'ack') await acknowledgeAlert(alertId, actionNote);
      else if (action === 'resolve') await resolveAlert(alertId, actionNote);
      else await reopenAlert(alertId, actionNote);
      setActionNote('');
    } finally {
      setBusyId(null);
    }
  };

  const statusBadgeClass = (st: SecurityAlert['status']) => {
    if (st === 'OPEN') return 'bg-light-error-container text-light-on-error-container';
    if (st === 'ACKNOWLEDGED') return 'bg-warning-container text-on-warning-container';
    return 'bg-success-container text-on-success-container';
  };

  const columns: Array<DataTableColumn<SecurityAlert>> = [
    {
      key: 'id',
      header: 'Alert',
      render: (row) => (
        <div className="flex flex-col gap-0.5">
          <span className="font-mono text-mono-sm font-bold text-light-tertiary">{row.id}</span>
          <span className="font-body text-body-sm text-light-on-surface-variant">{row.category}</span>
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
          {row.status !== 'RESOLVED' ? (
            <button
              type="button"
              disabled={busyId === row.id}
              onClick={() => void handleTransition(row.id, 'resolve')}
              className="px-2 py-1 rounded bg-light-secondary text-light-on-secondary font-body text-label-sm hover:bg-light-secondary/90"
            >
              Resolve
            </button>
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
        subtitle="Automatically triggered alerts for Critical/High findings, core control failures, unexpected scan errors, and recurring issues."
      />

      <section className="grid grid-cols-1 sm:grid-cols-3 gap-gutter-lg">
        <MetricCard
          label="Active / Open Alerts"
          value={String(openAlertsCount)}
          helperText="Open or Acknowledged requiring attention"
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
          label="Resolved Alerts"
          value={String(alerts.filter((a) => a.status === 'RESOLVED').length)}
          helperText="Closed and tracked for retest regression"
          icon={<CheckCircle2 className="w-5 h-5 text-success" />}
        />
      </section>

      <section className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-gutter-md flex flex-col md:flex-row md:items-end gap-gutter-md">
        <div className="flex-1">
          <SearchBar
            value={search}
            onChange={setSearch}
            placeholder="Search alerts by title, control ID, or URL..."
            ariaLabel="Search alerts"
          />
        </div>
        <FilterDropdown
          label="Severity"
          value={severityFilter}
          onChange={setSeverityFilter}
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
          onChange={setStatusFilter}
          options={[
            { value: 'ALL', label: 'All Statuses' },
            { value: 'OPEN', label: 'Open' },
            { value: 'ACKNOWLEDGED', label: 'Acknowledged' },
            { value: 'RESOLVED', label: 'Resolved' },
          ]}
        />
        <FilterDropdown
          label="Project"
          value={projectFilter}
          onChange={setProjectFilter}
          options={[
            { value: 'ALL', label: 'All Projects' },
            ...projects.map((p) => ({ value: p.id, label: p.name })),
          ]}
        />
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
          data={filteredAlerts}
          rowKey={(row) => row.id}
          onRowClick={(row) => setSelectedAlertId(row.id)}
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
              <div className="font-mono text-mono-sm text-light-on-surface-variant">
                Scan: {selectedAlert.scanId || 'N/A'} · Finding: {selectedAlert.findingId || 'N/A'}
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
                {selectedAlert.status !== 'RESOLVED' ? (
                  <button
                    type="button"
                    disabled={busyId === selectedAlert.id}
                    onClick={() => void handleTransition(selectedAlert.id, 'resolve')}
                    className="px-gutter-md py-gutter-xs rounded bg-light-secondary text-light-on-secondary font-body text-label-md hover:bg-light-secondary/90"
                  >
                    Mark as Resolved
                  </button>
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
    </div>
  );
};
