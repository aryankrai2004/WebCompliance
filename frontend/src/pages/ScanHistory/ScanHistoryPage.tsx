import React, { useMemo, useState } from 'react';
import { CalendarClock, FileText, Radar, RefreshCw } from 'lucide-react';
import { Link, useNavigate } from 'react-router-dom';
import { ROUTES } from '../../constants/routes';
import { useAppState } from '../../context/AppStateContext';
import { useDebounce } from '../../hooks/useDebounce';
import { useDocumentTitle } from '../../hooks/useDocumentTitle';
import { useRecordSearch } from '../../hooks/useRecordSearch';
import type { ScanRecord } from '../../types/compliance';
import { formatDuration } from '../../utils/formatters';
import { DataTable, type DataTableColumn } from '../../components/common/DataTable';
import { DetailsDrawer } from '../../components/common/DetailsDrawer';
import { FilterDropdown } from '../../components/common/FilterDropdown';
import { FrameworkBadge } from '../../components/common/FrameworkBadge';
import { IllustrativeNotice } from '../../components/common/IllustrativeNotice';
import { PageHeader } from '../../components/common/PageHeader';
import { Pagination } from '../../components/common/Pagination';
import { SearchBar } from '../../components/common/SearchBar';
import { StatusBadge } from '../../components/common/StatusBadge';

const PAGE_SIZE = 6;

export const ScanHistoryPage: React.FC = () => {
  useDocumentTitle('Scan History');
  const navigate = useNavigate();
  const { scans, projects, startRetestExecution } = useAppState();
  const [retestingId, setRetestingId] = useState<string | null>(null);

  const handleRetest = async (scanId: string) => {
    setRetestingId(scanId);
    try {
      await startRetestExecution(scanId);
      navigate(ROUTES.SCAN_EXECUTION);
    } finally {
      setRetestingId(null);
    }
  };

  const [search, setSearch] = useState('');
  const debouncedSearch = useDebounce(search, 180);
  const historySearch = useDebounce(search, 600);
  useRecordSearch(historySearch, 'scan_history');
  const [frameworkFilter, setFrameworkFilter] = useState('ALL');
  const [statusFilter, setStatusFilter] = useState('ALL');
  const [projectFilter, setProjectFilter] = useState('ALL');
  const [dateFrom, setDateFrom] = useState('');
  const [dateTo, setDateTo] = useState('');
  const [sortKey, setSortKey] = useState<'startedAt' | 'findingsCount' | 'domain'>('startedAt');
  const [sortDir, setSortDir] = useState<'asc' | 'desc'>('desc');
  const [page, setPage] = useState(1);
  const [selectedScan, setSelectedScan] = useState<ScanRecord | null>(null);

  const filteredScans = useMemo(() => {
    const q = debouncedSearch.trim().toLowerCase();
    return scans
      .filter((s) => {
        if (frameworkFilter !== 'ALL' && s.frameworks !== frameworkFilter) return false;
        if (statusFilter !== 'ALL' && s.status !== statusFilter) return false;
        if (projectFilter !== 'ALL' && s.projectId !== projectFilter) return false;
        const dayStr = s.startedAt.slice(0, 10);
        if (dateFrom && dayStr < dateFrom) return false;
        if (dateTo && dayStr > dateTo) return false;
        if (
          q &&
          !s.domain.toLowerCase().includes(q) &&
          !s.id.toLowerCase().includes(q) &&
          !s.targetUrl.toLowerCase().includes(q)
        ) {
          return false;
        }
        return true;
      })
      .sort((a, b) => {
        const factor = sortDir === 'asc' ? 1 : -1;
        if (sortKey === 'findingsCount') {
          return (a.findingsCount - b.findingsCount) * factor;
        }
        return a[sortKey].localeCompare(b[sortKey]) * factor;
      });
  }, [scans, debouncedSearch, frameworkFilter, statusFilter, projectFilter, dateFrom, dateTo, sortKey, sortDir]);

  const totalPages = Math.max(1, Math.ceil(filteredScans.length / PAGE_SIZE));
  const safePage = Math.min(page, totalPages);
  const paginatedScans = filteredScans.slice(
    (safePage - 1) * PAGE_SIZE,
    safePage * PAGE_SIZE,
  );

  const handleSortChange = (key: string) => {
    const typedKey = key as 'startedAt' | 'findingsCount' | 'domain';
    if (sortKey === typedKey) {
      setSortDir((d) => (d === 'asc' ? 'desc' : 'asc'));
    } else {
      setSortKey(typedKey);
      setSortDir('desc');
    }
  };

  const columns: Array<DataTableColumn<ScanRecord>> = [
    {
      key: 'id',
      header: 'Scan ID & Type',
      render: (row) => (
        <div className="flex flex-col gap-0.5">
          <span className="font-mono text-mono-sm text-light-tertiary font-bold">
            {row.id}
          </span>
          <span className="font-mono text-[11px] text-light-on-surface-variant">
            {row.scanType ?? 'INITIAL'}
          </span>
        </div>
      ),
    },
    {
      key: 'domain',
      header: 'Target Website',
      sortable: true,
      render: (row) => (
        <div className="flex flex-col">
          <span className="font-mono text-mono-md text-light-on-surface">{row.domain}</span>
          <span className="font-mono text-mono-sm text-light-on-surface-variant">
            {row.pagesCrawled} pages
          </span>
        </div>
      ),
    },
    {
      key: 'frameworks',
      header: 'Frameworks',
      render: (row) => <FrameworkBadge framework={row.frameworks} />,
    },
    {
      key: 'startedAt',
      header: 'Scan Date & Duration',
      sortable: true,
      render: (row) => (
        <div className="flex flex-col font-mono text-mono-sm tabular-nums">
          <span className="text-light-on-surface">{row.startedAt}</span>
          <span className="text-light-on-surface-variant">
            Duration: {formatDuration(row.durationSeconds)}
          </span>
        </div>
      ),
    },
    {
      key: 'status',
      header: 'Status',
      render: (row) => <StatusBadge status={row.status} compact />,
    },
    {
      key: 'findingsCount',
      header: 'Checks & Findings',
      sortable: true,
      render: (row) => (
        <div className="flex flex-col gap-0.5">
          <span className="font-mono text-mono-md tabular-nums font-bold">
            {row.findingsCount} finding(s)
          </span>
          <span className="font-mono text-[11px] text-light-on-surface-variant tabular-nums">
            P:{row.passedChecks ?? 0} F:{row.failedChecks ?? 0} W:{row.warningChecks ?? 0} M:{row.manualChecks ?? 0}
          </span>
        </div>
      ),
    },
    {
      key: 'actions',
      header: 'Actions',
      align: 'right',
      render: (row) => (
        <div className="inline-flex items-center gap-gutter-sm">
          <button
            type="button"
            onClick={() => setSelectedScan(row)}
            className="font-body text-label-md text-light-tertiary hover:underline"
          >
            Details
          </button>
          <button
            type="button"
            onClick={() => void handleRetest(row.id)}
            disabled={retestingId === row.id}
            className="inline-flex items-center gap-1 font-body text-label-md text-light-primary hover:underline disabled:opacity-50"
          >
            <RefreshCw className="w-3.5 h-3.5" aria-hidden="true" />
            <span>{retestingId === row.id ? 'Starting...' : 'Retest'}</span>
          </button>
          <button
            type="button"
            onClick={() => navigate(`${ROUTES.REPORTS}?scanId=${encodeURIComponent(row.id)}`)}
            className="font-body text-label-md text-light-secondary hover:underline"
          >
            Open Report
          </button>
        </div>
      ),
    },
  ];

  return (
    <div className="flex flex-col gap-gutter-lg">
      <PageHeader
        title="Scan History"
        subtitle="Browse completed and in-workspace website compliance assessments."
        actions={
          <div className="flex flex-wrap items-center gap-gutter-sm">
            <Link
              to={ROUTES.SCHEDULES}
              className="inline-flex items-center gap-gutter-xs px-gutter-md py-gutter-sm rounded border border-light-outline-variant bg-light-surface-container-lowest text-light-on-surface font-body text-label-lg hover:bg-light-surface-container"
            >
              <CalendarClock className="w-4 h-4 text-light-secondary" aria-hidden="true" />
              <span>Schedules &amp; Comparison</span>
            </Link>
            <Link
              to={ROUTES.NEW_SCAN}
              className="inline-flex items-center gap-gutter-sm px-gutter-md py-gutter-sm bg-light-primary text-light-on-primary rounded font-body text-label-lg hover:bg-light-primary-container"
            >
              <Radar className="w-4 h-4" aria-hidden="true" />
              <span>Start New Scan</span>
            </Link>
          </div>
        }
      />

      <IllustrativeNotice />

      {/* Search & Filter Toolbar */}
      <section className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-gutter-md flex flex-col md:flex-row md:items-end gap-gutter-md">
        <div className="flex-1">
          <SearchBar
            value={search}
            onChange={(val) => {
              setSearch(val);
              setPage(1);
            }}
            placeholder="Search by Scan ID, domain, or target URL..."
            ariaLabel="Search scan history"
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
            { value: 'BOTH', label: 'HIPAA + GDPR' },
            { value: 'HIPAA', label: 'HIPAA Only' },
            { value: 'GDPR', label: 'GDPR Only' },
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
          label="Status"
          value={statusFilter}
          onChange={(val) => {
            setStatusFilter(val);
            setPage(1);
          }}
          options={[
            { value: 'ALL', label: 'All Statuses' },
            { value: 'completed', label: 'Completed' },
            { value: 'running', label: 'Running' },
            { value: 'paused', label: 'Paused' },
            { value: 'failed', label: 'Failed' },
            { value: 'cancelled', label: 'Cancelled' },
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

      <DataTable
        columns={columns}
        data={paginatedScans}
        rowKey={(row) => row.id}
        sortKey={sortKey}
        sortDirection={sortDir}
        onSortChange={handleSortChange}
        footer={
          <Pagination
            currentPage={safePage}
            totalPages={totalPages}
            totalItems={filteredScans.length}
            pageSize={PAGE_SIZE}
            onPageChange={setPage}
          />
        }
      />

      <DetailsDrawer
        open={Boolean(selectedScan)}
        onClose={() => setSelectedScan(null)}
        title={selectedScan?.domain ?? ''}
        subtitle={selectedScan ? `${selectedScan.id} · ${selectedScan.startedAt}` : ''}
        headerBadge={
          selectedScan ? (
            <div className="flex items-center gap-gutter-xs">
              <FrameworkBadge framework={selectedScan.frameworks} />
              <StatusBadge status={selectedScan.status} compact />
            </div>
          ) : null
        }
        footer={
          selectedScan ? (
            <>
              <button
                type="button"
                onClick={() => {
                  setSelectedScan(null);
                  navigate(`${ROUTES.FINDINGS}?scanId=${encodeURIComponent(selectedScan.id)}`);
                }}
                className="px-gutter-md py-gutter-sm rounded border border-light-outline-variant bg-light-surface-container-lowest font-body text-label-md text-light-on-surface hover:bg-light-surface-container"
              >
                View Findings
              </button>
              <button
                type="button"
                onClick={() => {
                  setSelectedScan(null);
                  navigate(`${ROUTES.REPORTS}?scanId=${encodeURIComponent(selectedScan.id)}`);
                }}
                className="inline-flex items-center gap-gutter-xs px-gutter-md py-gutter-sm rounded bg-light-primary text-light-on-primary font-body text-label-md hover:bg-light-primary-container"
              >
                <FileText className="w-4 h-4" aria-hidden="true" />
                <span>Open Report</span>
              </button>
            </>
          ) : null
        }
      >
        {selectedScan ? (
          <div className="flex flex-col gap-gutter-md">
            <div className="grid grid-cols-2 gap-gutter-md p-gutter-md rounded bg-light-surface-container-low border border-border-subtle">
              <div>
                <div className="font-body text-label-sm text-light-on-surface-variant">
                  Target URL
                </div>
                <div className="font-mono text-mono-sm text-light-on-surface break-all">
                  {selectedScan.targetUrl}
                </div>
              </div>
              <div>
                <div className="font-body text-label-sm text-light-on-surface-variant">
                  Pages Crawled
                </div>
                <div className="font-mono text-mono-md text-light-on-surface tabular-nums">
                  {selectedScan.pagesCrawled}
                </div>
              </div>
              <div>
                <div className="font-body text-label-sm text-light-on-surface-variant">
                  HIPAA Outcome
                </div>
                <div className="pt-1">
                  <StatusBadge status={selectedScan.hipaaStatus} compact />
                </div>
              </div>
              <div>
                <div className="font-body text-label-sm text-light-on-surface-variant">
                  GDPR Outcome
                </div>
                <div className="pt-1">
                  <StatusBadge status={selectedScan.gdprStatus} compact />
                </div>
              </div>
            </div>
            <p className="font-body text-body-sm text-light-on-surface-variant">
              {selectedScan.isIllustrative
                ? 'This record belongs to the illustrative sample dataset.'
                : 'Recorded in current local workspace session.'}
            </p>
          </div>
        ) : null}
      </DetailsDrawer>
    </div>
  );
};
