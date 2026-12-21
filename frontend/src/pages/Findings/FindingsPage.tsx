import React, { useEffect, useMemo, useState } from 'react';
import { FileDown, FileSpreadsheet } from 'lucide-react';
import { useSearchParams } from 'react-router-dom';
import { SEVERITY_ORDER } from '../../constants/frameworks';
import { useAppState } from '../../context/AppStateContext';
import { useDebounce } from '../../hooks/useDebounce';
import { useDocumentTitle } from '../../hooks/useDocumentTitle';
import { useRecordSearch } from '../../hooks/useRecordSearch';
import type { Finding } from '../../types/compliance';
import { exportAsCsv, exportAsJson } from '../../utils/exporters';
import { DataTable, type DataTableColumn } from '../../components/common/DataTable';
import { FilterDropdown } from '../../components/common/FilterDropdown';
import { FrameworkBadge } from '../../components/common/FrameworkBadge';
import { IllustrativeNotice } from '../../components/common/IllustrativeNotice';
import { PageHeader } from '../../components/common/PageHeader';
import { Pagination } from '../../components/common/Pagination';
import { SearchBar } from '../../components/common/SearchBar';
import { SeverityBadge } from '../../components/common/SeverityBadge';
import { StatusBadge } from '../../components/common/StatusBadge';
import { FindingDetailsDrawer } from '../../components/findings/FindingDetailsDrawer';

const PAGE_SIZE = 7;

export const FindingsPage: React.FC = () => {
  useDocumentTitle('Findings & Evidence');
  const [searchParams] = useSearchParams();
  const initialScanId = searchParams.get('scanId') ?? '';

  const { findings, updateFindingStatus } = useAppState();

  const [search, setSearch] = useState(initialScanId);
  const debouncedSearch = useDebounce(search, 180);
  const historySearch = useDebounce(search, 600);
  useRecordSearch(historySearch === initialScanId ? '' : historySearch, 'findings');
  const [frameworkFilter, setFrameworkFilter] = useState('ALL');
  const [severityFilter, setSeverityFilter] = useState('ALL');
  const [statusFilter, setStatusFilter] = useState('ALL');
  const [lifecycleFilter, setLifecycleFilter] = useState('ALL');
  const [sortKey, setSortKey] = useState<'severity' | 'detectedAt' | 'id'>('severity');
  const [sortDir, setSortDir] = useState<'asc' | 'desc'>('asc');
  const [page, setPage] = useState(1);
  const [selectedFindingId, setSelectedFindingId] = useState<string | null>(null);

  useEffect(() => {
    if (initialScanId) {
      setSearch(initialScanId);
    }
  }, [initialScanId]);

  const filteredFindings = useMemo(() => {
    const q = debouncedSearch.trim().toLowerCase();
    return findings
      .filter((f) => {
        if (frameworkFilter !== 'ALL' && f.framework !== frameworkFilter) return false;
        if (severityFilter !== 'ALL' && f.severity !== severityFilter) return false;
        if (statusFilter !== 'ALL' && f.assessmentStatus !== statusFilter) return false;
        if (lifecycleFilter !== 'ALL' && f.lifecycleStatus !== lifecycleFilter) return false;
        if (
          q &&
          !f.id.toLowerCase().includes(q) &&
          !f.scanId.toLowerCase().includes(q) &&
          !f.title.toLowerCase().includes(q) &&
          !f.affectedUrl.toLowerCase().includes(q) &&
          !f.controlReference.toLowerCase().includes(q)
        ) {
          return false;
        }
        return true;
      })
      .sort((a, b) => {
        const factor = sortDir === 'asc' ? 1 : -1;
        if (sortKey === 'severity') {
          return (SEVERITY_ORDER[a.severity] - SEVERITY_ORDER[b.severity]) * factor;
        }
        return a[sortKey].localeCompare(b[sortKey]) * factor;
      });
  }, [
    findings,
    debouncedSearch,
    frameworkFilter,
    severityFilter,
    statusFilter,
    lifecycleFilter,
    sortKey,
    sortDir,
  ]);

  const totalPages = Math.max(1, Math.ceil(filteredFindings.length / PAGE_SIZE));
  const safePage = Math.min(page, totalPages);
  const paginatedFindings = filteredFindings.slice(
    (safePage - 1) * PAGE_SIZE,
    safePage * PAGE_SIZE,
  );

  const selectedFinding = useMemo(
    () => findings.find((f) => f.id === selectedFindingId) ?? null,
    [findings, selectedFindingId],
  );

  const handleSortChange = (key: string) => {
    const typed = key as 'severity' | 'detectedAt' | 'id';
    if (sortKey === typed) {
      setSortDir((d) => (d === 'asc' ? 'desc' : 'asc'));
    } else {
      setSortKey(typed);
      setSortDir('asc');
    }
  };

  const columns: Array<DataTableColumn<Finding>> = [
    {
      key: 'id',
      header: 'Finding ID',
      sortable: true,
      render: (row) => (
        <span className="font-mono text-mono-sm text-light-tertiary font-bold">
          {row.id}
        </span>
      ),
    },
    {
      key: 'framework',
      header: 'Framework',
      render: (row) => <FrameworkBadge framework={row.framework} />,
    },
    {
      key: 'severity',
      header: 'Severity',
      sortable: true,
      render: (row) => <SeverityBadge severity={row.severity} />,
    },
    {
      key: 'title',
      header: 'Finding & Affected URL',
      render: (row) => (
        <div className="flex flex-col gap-0.5 max-w-md">
          <span className="font-body text-label-md text-light-on-surface">{row.title}</span>
          <span className="font-mono text-mono-sm text-light-on-surface-variant truncate">
            {row.affectedUrl}
          </span>
        </div>
      ),
    },
    {
      key: 'assessmentStatus',
      header: 'Check Status',
      render: (row) => <StatusBadge status={row.assessmentStatus} compact />,
    },
    {
      key: 'lifecycleStatus',
      header: 'Review State',
      render: (row) => (
        <span className="font-body text-body-sm text-light-on-surface">
          {row.lifecycleStatus}
        </span>
      ),
    },
    {
      key: 'action',
      header: 'Details',
      align: 'right',
      render: (row) => (
        <button
          type="button"
          onClick={(e) => {
            e.stopPropagation();
            setSelectedFindingId(row.id);
          }}
          className="font-body text-label-md text-light-secondary hover:underline"
        >
          Inspect
        </button>
      ),
    },
  ];

  return (
    <div className="flex flex-col gap-gutter-lg">
      <PageHeader
        title="Findings & Evidence"
        subtitle="Review technical findings, inspect redacted evidence, and manage remediation status."
        actions={
          <div className="flex flex-wrap items-center gap-gutter-xs">
            <button
              type="button"
              onClick={() => exportAsJson('findings-export', filteredFindings)}
              className="inline-flex items-center gap-1.5 px-gutter-md py-gutter-sm rounded border border-light-outline-variant bg-light-surface-container-lowest font-body text-label-md text-light-on-surface hover:bg-light-surface-container"
            >
              <FileDown className="w-4 h-4" aria-hidden="true" />
              <span>Export JSON</span>
            </button>
            <button
              type="button"
              onClick={() =>
                exportAsCsv(
                  'findings-export',
                  [
                    'Finding ID',
                    'Scan ID',
                    'Framework',
                    'Severity',
                    'Check Status',
                    'Review State',
                    'Control Reference',
                    'Title',
                    'Affected URL',
                  ],
                  filteredFindings.map((f) => [
                    f.id,
                    f.scanId,
                    f.framework,
                    f.severity,
                    f.assessmentStatus,
                    f.lifecycleStatus,
                    f.controlReference,
                    f.title,
                    f.affectedUrl,
                  ]),
                )
              }
              className="inline-flex items-center gap-1.5 px-gutter-md py-gutter-sm rounded border border-light-outline-variant bg-light-surface-container-lowest font-body text-label-md text-light-on-surface hover:bg-light-surface-container"
            >
              <FileSpreadsheet className="w-4 h-4" aria-hidden="true" />
              <span>Export CSV</span>
            </button>
          </div>
        }
      />

      <IllustrativeNotice />

      {/* Filters */}
      <section className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-gutter-md grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-6 gap-gutter-md items-end">
        <div className="sm:col-span-2">
          <SearchBar
            value={search}
            onChange={(val) => {
              setSearch(val);
              setPage(1);
            }}
            placeholder="Search ID, scan ID, URL, or control ref..."
            ariaLabel="Search findings"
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
          label="Check Status"
          value={statusFilter}
          onChange={(val) => {
            setStatusFilter(val);
            setPage(1);
          }}
          options={[
            { value: 'ALL', label: 'All Check Statuses' },
            { value: 'PASS', label: 'PASS' },
            { value: 'FAIL', label: 'FAIL' },
            { value: 'WARNING', label: 'WARNING' },
            { value: 'MANUAL_REVIEW', label: 'MANUAL_REVIEW' },
            { value: 'NOT_APPLICABLE', label: 'NOT_APPLICABLE' },
          ]}
        />
        <FilterDropdown
          label="Review State"
          value={lifecycleFilter}
          onChange={(val) => {
            setLifecycleFilter(val);
            setPage(1);
          }}
          options={[
            { value: 'ALL', label: 'All Review States' },
            { value: 'Open', label: 'Open' },
            { value: 'In Review', label: 'In Review' },
            { value: 'Resolved', label: 'Resolved' },
            { value: 'Accepted Risk', label: 'Accepted Risk' },
          ]}
        />
      </section>

      <DataTable
        columns={columns}
        data={paginatedFindings}
        rowKey={(row) => row.id}
        sortKey={sortKey}
        sortDirection={sortDir}
        onSortChange={handleSortChange}
        onRowClick={(row) => setSelectedFindingId(row.id)}
        footer={
          <Pagination
            currentPage={safePage}
            totalPages={totalPages}
            totalItems={filteredFindings.length}
            pageSize={PAGE_SIZE}
            onPageChange={setPage}
          />
        }
      />

      <FindingDetailsDrawer
        finding={selectedFinding}
        onClose={() => setSelectedFindingId(null)}
        onStatusChange={(id, status) => {
          void updateFindingStatus(id, status);
        }}
      />
    </div>
  );
};
