import React, { useMemo, useState } from 'react';
import { AlertCircle, ShieldCheck } from 'lucide-react';
import { Link } from 'react-router-dom';
import { ROUTES } from '../../constants/routes';
import { useAppState } from '../../context/AppStateContext';
import { useDebounce } from '../../hooks/useDebounce';
import { useDocumentTitle } from '../../hooks/useDocumentTitle';
import { useRecordSearch } from '../../hooks/useRecordSearch';
import type { ControlCheckItem } from '../../types/compliance';
import { DataTable, type DataTableColumn } from '../../components/common/DataTable';
import { DetailsDrawer } from '../../components/common/DetailsDrawer';
import { FilterDropdown } from '../../components/common/FilterDropdown';
import { IllustrativeNotice } from '../../components/common/IllustrativeNotice';
import { PageHeader } from '../../components/common/PageHeader';
import { SearchBar } from '../../components/common/SearchBar';
import { StatusBadge } from '../../components/common/StatusBadge';

export const HipaaAssessmentPage: React.FC = () => {
  useDocumentTitle('HIPAA Assessment');
  const { hipaaCategories, hipaaControls } = useAppState();

  const [search, setSearch] = useState('');
  const debouncedSearch = useDebounce(search, 180);
  const historySearch = useDebounce(search, 600);
  useRecordSearch(historySearch, 'hipaa_controls');
  const [statusFilter, setStatusFilter] = useState('ALL');
  const [categoryFilter, setCategoryFilter] = useState('ALL');
  const [selectedControl, setSelectedControl] = useState<ControlCheckItem | null>(null);

  const filteredControls = useMemo(() => {
    const q = debouncedSearch.trim().toLowerCase();
    return hipaaControls.filter((c) => {
      if (statusFilter !== 'ALL' && c.status !== statusFilter) return false;
      if (categoryFilter !== 'ALL' && c.category !== categoryFilter) return false;
      if (
        q &&
        !c.title.toLowerCase().includes(q) &&
        !c.controlRef.toLowerCase().includes(q) &&
        !c.affectedUrl.toLowerCase().includes(q)
      ) {
        return false;
      }
      return true;
    });
  }, [hipaaControls, debouncedSearch, statusFilter, categoryFilter]);

  const columns: Array<DataTableColumn<ControlCheckItem>> = [
    {
      key: 'id',
      header: 'Check ID',
      render: (row) => (
        <span className="font-mono text-mono-sm text-light-tertiary font-bold">
          {row.id}
        </span>
      ),
    },
    {
      key: 'controlRef',
      header: 'CFR Reference',
      render: (row) => (
        <span className="font-mono text-mono-sm text-light-on-surface-variant whitespace-nowrap">
          {row.controlRef}
        </span>
      ),
    },
    {
      key: 'title',
      header: 'Control & Safeguard Check',
      render: (row) => (
        <div className="flex flex-col gap-0.5">
          <span className="font-body text-label-md text-light-on-surface">{row.title}</span>
          <span className="font-body text-body-sm text-light-on-surface-variant">
            {row.category}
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
      key: 'manual',
      header: 'Spec & Automation',
      render: (row) => (
        <div className="flex flex-col gap-0.5">
          <span className="font-body text-body-sm text-light-on-surface">
            {row.specificationType ?? (row.manualVerificationRequired ? 'Addressable' : 'Required')} ·{' '}
            {row.automationLevel ?? (row.manualVerificationRequired ? 'Manual' : 'Automated')}
          </span>
          {row.approvalStatus ? (
            <span className="font-mono text-mono-sm text-light-on-surface-variant">
              Approval: {row.approvalStatus}
            </span>
          ) : null}
        </div>
      ),
    },
    {
      key: 'action',
      header: 'Evidence',
      align: 'right',
      render: (row) => (
        <button
          type="button"
          onClick={() => setSelectedControl(row)}
          className="font-body text-label-md text-light-tertiary hover:underline"
        >
          Inspect
        </button>
      ),
    },
  ];

  return (
    <div className="flex flex-col gap-gutter-lg">
      <PageHeader
        title="HIPAA Technical Safeguard Assessment"
        subtitle="Evaluate website encryption, access controls, audit indicators, and potential PHI exposure."
        badge={
          <span className="inline-flex items-center gap-1 px-gutter-sm py-gutter-xs rounded-full bg-light-tertiary-container text-light-on-tertiary-container font-body text-label-sm">
            <ShieldCheck className="w-3.5 h-3.5" aria-hidden="true" />
            <span>45 CFR Part 164 Indicators</span>
          </span>
        }
      />

      {/* Explicit HIPAA Scope Limitation Disclaimer */}
      <div className="p-gutter-md rounded-md bg-light-tertiary-container/60 border border-light-tertiary/30 flex items-start gap-gutter-sm">
        <AlertCircle className="w-5 h-5 text-light-tertiary shrink-0 mt-0.5" aria-hidden="true" />
        <div className="flex flex-col gap-gutter-xs">
          <div className="font-body text-label-md text-light-on-tertiary-container">
            Automated Scanning Scope Limitation
          </div>
          <p className="font-body text-body-sm text-light-on-tertiary-container">
            An automated website scan evaluates public and synthetic-authenticated technical
            safeguard indicators only. It does <strong>not</strong> prove complete HIPAA
            compliance, which also requires administrative safeguards, physical safeguards,
            Business Associate Agreements (BAAs), and internal backend audit verification.
          </p>
        </div>
      </div>

      <IllustrativeNotice />

      {/* HIPAA Control Categories Breakdown */}
      <section
        aria-label="HIPAA Control Categories"
        className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-gutter-lg"
      >
        {hipaaCategories.map((cat) => (
          <article
            key={cat.id}
            className="bg-light-surface-container-lowest border border-light-outline-variant border-t-4 border-t-light-tertiary rounded-md p-gutter-lg flex flex-col justify-between gap-gutter-sm"
          >
            <div className="flex flex-col gap-gutter-xs">
              <span className="font-mono text-mono-sm text-light-tertiary font-bold">
                {cat.cfrReference}
              </span>
              <h2 className="font-headline text-headline-sm text-light-on-surface">
                {cat.name}
              </h2>
            </div>
            <div className="grid grid-cols-4 gap-gutter-xs pt-gutter-xs text-center">
              <div className="p-1.5 rounded bg-light-surface-container-low">
                <div className="font-mono text-mono-sm text-success font-bold tabular-nums">
                  {cat.passed}
                </div>
                <div className="font-body text-[11px] text-light-on-surface-variant">Pass</div>
              </div>
              <div className="p-1.5 rounded bg-light-surface-container-low">
                <div className="font-mono text-mono-sm text-light-error font-bold tabular-nums">
                  {cat.failed}
                </div>
                <div className="font-body text-[11px] text-light-on-surface-variant">Fail</div>
              </div>
              <div className="p-1.5 rounded bg-light-surface-container-low">
                <div className="font-mono text-mono-sm text-warning font-bold tabular-nums">
                  {cat.warnings}
                </div>
                <div className="font-body text-[11px] text-light-on-surface-variant">Warn</div>
              </div>
              <div className="p-1.5 rounded bg-light-surface-container-low">
                <div className="font-mono text-mono-sm text-light-tertiary font-bold tabular-nums">
                  {cat.manualReview}
                </div>
                <div className="font-body text-[11px] text-light-on-surface-variant">Manual</div>
              </div>
            </div>
          </article>
        ))}
      </section>

      {/* Filter Bar */}
      <section className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-gutter-md flex flex-col md:flex-row md:items-end gap-gutter-md">
        <div className="flex-1">
          <SearchBar
            value={search}
            onChange={setSearch}
            placeholder="Filter HIPAA checks by title, CFR reference, or URL..."
            ariaLabel="Search HIPAA controls"
          />
        </div>
        <FilterDropdown
          label="Category"
          value={categoryFilter}
          onChange={setCategoryFilter}
          options={[
            { value: 'ALL', label: 'All Categories' },
            ...hipaaCategories.map((c) => ({ value: c.name, label: c.name })),
          ]}
        />
        <FilterDropdown
          label="Status"
          value={statusFilter}
          onChange={setStatusFilter}
          options={[
            { value: 'ALL', label: 'All Statuses' },
            { value: 'PASS', label: 'PASS' },
            { value: 'FAIL', label: 'FAIL' },
            { value: 'WARNING', label: 'WARNING' },
            { value: 'MANUAL_REVIEW', label: 'MANUAL_REVIEW' },
          ]}
        />
      </section>

      <DataTable
        columns={columns}
        data={filteredControls}
        rowKey={(row) => row.id}
        onRowClick={setSelectedControl}
      />

      <DetailsDrawer
        open={Boolean(selectedControl)}
        onClose={() => setSelectedControl(null)}
        title={selectedControl?.title ?? ''}
        subtitle={
          selectedControl
            ? `${selectedControl.id} · ${selectedControl.controlRef}`
            : ''
        }
        headerBadge={
          selectedControl ? <StatusBadge status={selectedControl.status} /> : null
        }
      >
        {selectedControl ? (
          <div className="flex flex-col gap-gutter-md">
            <div>
              <div className="font-body text-label-sm text-light-on-surface-variant">
                Affected URL
              </div>
              <div className="font-mono text-mono-sm text-light-on-surface break-all">
                {selectedControl.affectedUrl}
              </div>
            </div>
            <div>
              <h3 className="font-headline text-headline-sm text-light-on-surface">
                Control Objective
              </h3>
              <p className="font-body text-body-md text-light-on-surface-variant mt-1">
                {selectedControl.description}
              </p>
            </div>
            <div>
              <h3 className="font-headline text-headline-sm text-light-on-surface">
                Methodology &amp; Result Details
              </h3>
              <div className="mt-1 grid grid-cols-1 gap-gutter-xs p-gutter-sm rounded bg-light-surface-container-low border border-border-subtle font-body text-body-sm">
                <div>
                  <strong>Specification:</strong> {selectedControl.specificationType ?? 'Required'} ·{' '}
                  <strong>Automation:</strong> {selectedControl.automationLevel ?? 'Automated'}
                </div>
                {selectedControl.expectedResult ? (
                  <div>
                    <strong>Expected:</strong> {selectedControl.expectedResult}
                  </div>
                ) : null}
                {selectedControl.actualResult ? (
                  <div>
                    <strong>Actual:</strong> {selectedControl.actualResult}
                  </div>
                ) : null}
                {selectedControl.approvalStatus ? (
                  <div>
                    <strong>Reviewer Approval:</strong> {selectedControl.approvalStatus}
                  </div>
                ) : null}
              </div>
            </div>
            <div>
              <h3 className="font-headline text-headline-sm text-light-on-surface">
                Observed Evidence
              </h3>
              <pre className="mt-1 p-gutter-md rounded bg-light-surface-container-low border border-light-outline-variant font-mono text-mono-sm whitespace-pre-wrap break-words">
                {selectedControl.evidenceSummary}
              </pre>
            </div>
            <div>
              <h3 className="font-headline text-headline-sm text-light-on-surface">
                Remediation &amp; Manual Verification
              </h3>
              <p className="font-body text-body-md text-light-on-surface bg-light-tertiary-container/40 border border-light-tertiary/20 rounded p-gutter-md mt-1">
                {selectedControl.remediation}
              </p>
              {selectedControl.manualVerificationRequired ? (
                <div className="mt-gutter-sm">
                  <Link
                    to={ROUTES.GOVERNANCE}
                    className="inline-flex items-center px-gutter-md py-gutter-xs rounded bg-light-tertiary text-light-on-tertiary font-body text-label-md hover:bg-light-tertiary/90"
                  >
                    Upload Manual Evidence in Governance Workspace
                  </Link>
                </div>
              ) : null}
            </div>
          </div>
        ) : null}
      </DetailsDrawer>
    </div>
  );
};
