import React from 'react';
import { KeyRound, Lock, ShieldAlert } from 'lucide-react';
import { useAppState } from '../../context/AppStateContext';
import { useDocumentTitle } from '../../hooks/useDocumentTitle';
import { DataTable, type DataTableColumn } from '../../components/common/DataTable';
import { PageHeader } from '../../components/common/PageHeader';
import { StatusBadge } from '../../components/common/StatusBadge';
import type { ControlCheckItem } from '../../types/compliance';

const TECHNICAL_SECURITY_IDS = new Set([
  'HIPAA-CHK-001',
  'HIPAA-CHK-002',
  'HIPAA-CHK-003',
  'HIPAA-CHK-004',
  'HIPAA-CHK-005',
  'HIPAA-CHK-006',
  'HIPAA-CHK-007',
  'HIPAA-CHK-008',
  'HIPAA-CHK-011',
  'HIPAA-CHK-012',
]);

export const SecurityAssessmentPage: React.FC = () => {
  useDocumentTitle('Security & API Assessment');
  const { hipaaControls, activeExecution } = useAppState();

  const technicalChecks = hipaaControls.filter((c) => TECHNICAL_SECURITY_IDS.has(c.id));

  const columns: Array<DataTableColumn<ControlCheckItem>> = [
    {
      key: 'id',
      header: 'Check ID',
      render: (row) => (
        <span className="font-mono text-mono-sm font-bold text-light-tertiary">
          {row.id}
        </span>
      ),
    },
    {
      key: 'title',
      header: 'Technical Security Control',
      render: (row) => (
        <div className="flex flex-col gap-0.5">
          <span className="font-body text-label-md text-light-on-surface">{row.title}</span>
          <span className="font-body text-body-sm text-light-on-surface-variant">
            {row.methodology || 'Automated Check'}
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
      key: 'evidenceSummary',
      header: 'Observed Result',
      render: (row) => (
        <span className="font-body text-body-sm text-light-on-surface-variant">
          {row.evidenceSummary}
        </span>
      ),
    },
  ];

  return (
    <div className="flex flex-col gap-gutter-lg">
      <PageHeader
        title="Technical Security & API Assessment"
        subtitle="Review TLS, HSTS, security headers, CORS, CSRF, error leakage, OpenAPI authentication, and synthetic auth results."
      />

      <div className="grid grid-cols-1 md:grid-cols-3 gap-gutter-lg">
        <article className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-gutter-lg flex flex-col gap-gutter-xs">
          <div className="flex items-center gap-gutter-xs font-headline text-headline-sm text-light-tertiary">
            <Lock className="w-4 h-4" aria-hidden="true" />
            <span>Transport &amp; Headers</span>
          </div>
          <p className="font-body text-body-sm text-light-on-surface-variant">
            Verifies HTTPS redirect, TLS 1.2/1.3, certificate expiry/chain, HSTS, CSP directives, and cookie flags.
          </p>
        </article>
        <article className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-gutter-lg flex flex-col gap-gutter-xs">
          <div className="flex items-center gap-gutter-xs font-headline text-headline-sm text-light-primary">
            <ShieldAlert className="w-4 h-4" aria-hidden="true" />
            <span>CORS, CSRF &amp; Leakage</span>
          </div>
          <p className="font-body text-body-sm text-light-on-surface-variant">
            Detects arbitrary Origin reflection, missing form CSRF tokens, stack trace leakage, exposed secrets, and optional OWASP ZAP / safe probes.
          </p>
        </article>
        <article className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-gutter-lg flex flex-col gap-gutter-xs">
          <div className="flex items-center gap-gutter-xs font-headline text-headline-sm text-light-secondary">
            <KeyRound className="w-4 h-4" aria-hidden="true" />
            <span>Synthetic Auth &amp; API</span>
          </div>
          <p className="font-body text-body-sm text-light-on-surface-variant">
            Evaluates OpenAPI security schemes and ephemeral synthetic login, session rotation, logout invalidation, and cross-account isolation.
          </p>
        </article>
      </div>

      {activeExecution?.syntheticAuthSummary &&
      Object.keys(activeExecution.syntheticAuthSummary).length > 0 ? (
        <section className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-gutter-lg">
          <h2 className="font-headline text-headline-sm text-light-on-surface mb-2">
            Latest Synthetic Auth Summary ({activeExecution.scanId})
          </h2>
          <pre className="p-gutter-md rounded bg-light-surface-container-low font-mono text-mono-sm whitespace-pre-wrap">
            {JSON.stringify(activeExecution.syntheticAuthSummary, null, 2)}
          </pre>
        </section>
      ) : null}

      <DataTable
        columns={columns}
        data={technicalChecks}
        rowKey={(row) => row.id}
      />
    </div>
  );
};
