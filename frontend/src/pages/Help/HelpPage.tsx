import React from 'react';
import {
  AlertTriangle,
  BookOpen,
  FileText,
  Gavel,
  Radar,
  ShieldCheck,
  ShieldAlert,
} from 'lucide-react';
import { Link } from 'react-router-dom';
import { ROUTES } from '../../constants/routes';
import { useDocumentTitle } from '../../hooks/useDocumentTitle';
import { PageHeader } from '../../components/common/PageHeader';
import { SeverityBadge } from '../../components/common/SeverityBadge';
import { StatusBadge } from '../../components/common/StatusBadge';

export const HelpPage: React.FC = () => {
  useDocumentTitle('Help & Documentation');

  return (
    <div className="flex flex-col gap-gutter-lg">
      <PageHeader
        title="Help & Documentation"
        subtitle="Operational guidance, regulatory scope explanations, status definitions, and local privacy architecture."
        actions={
          <Link
            to={ROUTES.NEW_SCAN}
            className="inline-flex items-center gap-gutter-sm px-gutter-md py-gutter-sm rounded bg-light-primary text-light-on-primary font-body text-label-lg hover:bg-light-primary-container"
          >
            <Radar className="w-4 h-4" aria-hidden="true" />
            <span>Start New Scan</span>
          </Link>
        }
      />

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-gutter-lg">
        {/* Application Overview */}
        <section className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-gutter-lg flex flex-col gap-gutter-sm">
          <div className="flex items-center gap-gutter-sm">
            <BookOpen className="w-5 h-5 text-light-primary" aria-hidden="true" />
            <h2 className="font-headline text-headline-md text-light-on-surface">
              Platform Overview
            </h2>
          </div>
          <p className="font-body text-body-md text-light-on-surface-variant">
            WebCompliance Scanner is a local-first assessment platform designed to help
            compliance officers, privacy engineers, and auditors inspect authorized websites
            for technical indicators aligned with HIPAA and GDPR requirements.
          </p>
          <h3 className="font-headline text-headline-sm text-light-on-surface pt-gutter-xs">
            How to Start an Assessment
          </h3>
          <ol className="list-decimal pl-5 flex flex-col gap-1 font-body text-body-md text-light-on-surface-variant">
            <li>Open New Website Scan and enter the authorized root URL.</li>
            <li>Validate URL syntax and confirm written testing authorization.</li>
            <li>Select HIPAA, GDPR, or both frameworks and configure crawl depth.</li>
            <li>Review Privacy Settings and launch the assessment.</li>
          </ol>
        </section>

        {/* Privacy & Local Storage */}
        <section className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-gutter-lg flex flex-col gap-gutter-sm">
          <div className="flex items-center gap-gutter-sm">
            <ShieldAlert className="w-5 h-5 text-light-secondary" aria-hidden="true" />
            <h2 className="font-headline text-headline-md text-light-on-surface">
              Privacy &amp; Local Storage Architecture
            </h2>
          </div>
          <p className="font-body text-body-md text-light-on-surface-variant">
            The frontend loads fonts and UI assets locally with zero external analytics, zero
            cloud storage uploads, and zero browser persistence of sensitive evidence in{' '}
            <code className="font-mono text-mono-sm">localStorage</code> or{' '}
            <code className="font-mono text-mono-sm">sessionStorage</code>.
          </p>
          <p className="font-body text-body-md text-light-on-surface-variant">
            When integrated with the Python backend, scans, redacted evidence, and SQLite
            records remain inside <code className="font-mono text-mono-sm">./local-data/</code>.
            For strict air-gapped audits, enforce outbound network isolation at the host
            firewall level.
          </p>
        </section>

        {/* HIPAA Assessment */}
        <section className="bg-light-surface-container-lowest border border-light-outline-variant border-t-4 border-t-light-tertiary rounded-md p-gutter-lg flex flex-col gap-gutter-sm">
          <div className="flex items-center gap-gutter-sm">
            <ShieldCheck className="w-5 h-5 text-light-tertiary" aria-hidden="true" />
            <h2 className="font-headline text-headline-md text-light-on-surface">
              HIPAA Assessment Scope
            </h2>
          </div>
          <p className="font-body text-body-md text-light-on-surface-variant">
            Focuses on observable web-layer indicators mapped to 45 CFR §164.312 technical
            safeguards: TLS transport enforcement, session cookie flags, authentication/MFA
            indicators, URL PHI leakage, and third-party script exposure.
          </p>
        </section>

        {/* GDPR Assessment */}
        <section className="bg-light-surface-container-lowest border border-light-outline-variant border-t-4 border-t-light-secondary rounded-md p-gutter-lg flex flex-col gap-gutter-sm">
          <div className="flex items-center gap-gutter-sm">
            <Gavel className="w-5 h-5 text-light-secondary" aria-hidden="true" />
            <h2 className="font-headline text-headline-md text-light-on-surface">
              GDPR Assessment Scope
            </h2>
          </div>
          <p className="font-body text-body-md text-light-on-surface-variant">
            Evaluates transparency notices, cookie consent banner symmetry, pre-consent
            cookies and trackers, form data minimization, data subject rights links, and
            cross-border third-party resource disclosures.
          </p>
        </section>
      </div>

      {/* Findings & Severity Guide */}
      <section className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-gutter-lg flex flex-col gap-gutter-md">
        <h2 className="font-headline text-headline-md text-light-on-surface">
          Findings, Statuses &amp; Severity Guide
        </h2>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-gutter-lg">
          <div className="flex flex-col gap-gutter-sm">
            <h3 className="font-headline text-headline-sm text-light-on-surface">
              Assessment Statuses
            </h3>
            <ul className="flex flex-col gap-gutter-xs font-body text-body-sm text-light-on-surface-variant">
              <li className="flex items-center gap-2">
                <StatusBadge status="PASS" compact />
                <span>Expected technical safeguard or disclosure observed.</span>
              </li>
              <li className="flex items-center gap-2">
                <StatusBadge status="FAIL" compact />
                <span>Missing safeguard, pre-consent tracker, or exposure indicator.</span>
              </li>
              <li className="flex items-center gap-2">
                <StatusBadge status="WARNING" compact />
                <span>Partial or ambiguous configuration needing review.</span>
              </li>
              <li className="flex items-center gap-2">
                <StatusBadge status="MANUAL_REVIEW" compact />
                <span>Cannot be verified externally; requires auditor inspection.</span>
              </li>
              <li className="flex items-center gap-2">
                <StatusBadge status="NOT_APPLICABLE" compact />
                <span>Control outside selected framework scope.</span>
              </li>
            </ul>
          </div>

          <div className="flex flex-col gap-gutter-sm">
            <h3 className="font-headline text-headline-sm text-light-on-surface">
              Severity Levels
            </h3>
            <ul className="flex flex-col gap-gutter-xs font-body text-body-sm text-light-on-surface-variant">
              <li className="flex items-center gap-2">
                <SeverityBadge severity="Critical" />
                <span>Direct ePHI exposure indicator, broken auth, or pre-consent tracking.</span>
              </li>
              <li className="flex items-center gap-2">
                <SeverityBadge severity="High" />
                <span>Significant security header, session, or consent-control deficiency.</span>
              </li>
              <li className="flex items-center gap-2">
                <SeverityBadge severity="Medium" />
                <span>Undisclosed transfer or control requiring manual validation.</span>
              </li>
              <li className="flex items-center gap-2">
                <SeverityBadge severity="Low" />
                <span>Minor minimization or hardening improvement opportunity.</span>
              </li>
            </ul>
          </div>
        </div>
      </section>

      {/* Reports & Known Limitations */}
      <section className="grid grid-cols-1 lg:grid-cols-2 gap-gutter-lg">
        <article className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-gutter-lg flex flex-col gap-gutter-sm">
          <div className="flex items-center gap-gutter-sm">
            <FileText className="w-5 h-5 text-light-tertiary" aria-hidden="true" />
            <h2 className="font-headline text-headline-md text-light-on-surface">
              Reports &amp; Exports
            </h2>
          </div>
          <p className="font-body text-body-md text-light-on-surface-variant">
            Reports combine scan metadata, severity summaries, and redacted technical findings.
            You can preview reports directly, print/save to PDF, or export structured JSON and
            CSV files locally.
          </p>
        </article>

        <article className="bg-warning-container/50 border border-warning/30 rounded-md p-gutter-lg flex flex-col gap-gutter-sm">
          <div className="flex items-center gap-gutter-sm">
            <AlertTriangle className="w-5 h-5 text-warning" aria-hidden="true" />
            <h2 className="font-headline text-headline-md text-light-on-surface">
              Known Limitations
            </h2>
          </div>
          <p className="font-body text-body-md text-light-on-surface-variant">
            Automated website scanning cannot assess organizational policies, Business
            Associate Agreements, server-side database encryption at rest, or legal adequacy of
            privacy notices. Always pair automated findings with qualified compliance review.
          </p>
        </article>
      </section>
    </div>
  );
};
