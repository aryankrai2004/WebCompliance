import React, { useMemo, useState } from 'react';
import { Cookie, Gavel, Globe2 } from 'lucide-react';
import { useAppState } from '../../context/AppStateContext';
import { useDebounce } from '../../hooks/useDebounce';
import { useDocumentTitle } from '../../hooks/useDocumentTitle';
import { useRecordSearch } from '../../hooks/useRecordSearch';
import type { GdprTrackerIndicator } from '../../types/compliance';
import { DataTable, type DataTableColumn } from '../../components/common/DataTable';
import { FilterDropdown } from '../../components/common/FilterDropdown';
import { IllustrativeNotice } from '../../components/common/IllustrativeNotice';
import { PageHeader } from '../../components/common/PageHeader';
import { ProgressBar } from '../../components/common/ProgressBar';
import { SearchBar } from '../../components/common/SearchBar';
import { StatusBadge } from '../../components/common/StatusBadge';

export const GdprAssessmentPage: React.FC = () => {
  useDocumentTitle('GDPR Assessment');
  const { gdprCategories, gdprTrackers, gdprConsentTest } = useAppState();

  const [search, setSearch] = useState('');
  const debouncedSearch = useDebounce(search, 180);
  const historySearch = useDebounce(search, 600);
  useRecordSearch(historySearch, 'gdpr_controls');
  const [preConsentFilter, setPreConsentFilter] = useState('ALL');
  const [categoryFilter, setCategoryFilter] = useState('ALL');

  const filteredTrackers = useMemo(() => {
    const q = debouncedSearch.trim().toLowerCase();
    return gdprTrackers.filter((t) => {
      if (preConsentFilter === 'PRE_CONSENT' && !t.loadedPreConsent) return false;
      if (preConsentFilter === 'BLOCKED' && t.loadedPreConsent) return false;
      if (categoryFilter !== 'ALL' && t.category !== categoryFilter) return false;
      if (
        q &&
        !t.vendorName.toLowerCase().includes(q) &&
        !t.domain.toLowerCase().includes(q) &&
        !t.transferRegion.toLowerCase().includes(q)
      ) {
        return false;
      }
      return true;
    });
  }, [gdprTrackers, debouncedSearch, preConsentFilter, categoryFilter]);

  const columns: Array<DataTableColumn<GdprTrackerIndicator>> = [
    {
      key: 'vendorName',
      header: 'Third-Party Resource',
      render: (row) => (
        <div className="flex flex-col">
          <span className="font-body text-label-md text-light-on-surface">
            {row.vendorName}
          </span>
          <span className="font-mono text-mono-sm text-light-on-surface-variant">
            {row.domain}
          </span>
        </div>
      ),
    },
    {
      key: 'category',
      header: 'Category',
      render: (row) => (
        <span className="font-body text-body-sm text-light-on-surface">{row.category}</span>
      ),
    },
    {
      key: 'loadedPreConsent',
      header: 'Consent State Behavior',
      render: (row) => (
        <div className="flex flex-col gap-0.5">
          <span
            className={`inline-flex items-center gap-1 font-body text-label-sm ${
              row.loadedPreConsent ? 'text-light-error' : 'text-success'
            }`}
          >
            <Cookie className="w-3.5 h-3.5" aria-hidden="true" />
            <span>{row.loadedPreConsent ? 'Fired Before Consent' : 'Gated Pre-Consent'}</span>
          </span>
          {typeof row.postRejectBlocked === 'boolean' ? (
            <span className="font-body text-body-sm text-light-on-surface-variant">
              Post-reject: {row.postRejectBlocked ? 'Blocked' : 'Still Active'}
            </span>
          ) : null}
        </div>
      ),
    },
    {
      key: 'cookiesSetCount',
      header: 'Cookies Set',
      render: (row) => (
        <span className="font-mono text-mono-md tabular-nums">{row.cookiesSetCount}</span>
      ),
    },
    {
      key: 'transferRegion',
      header: 'Transfer Region & Notice',
      render: (row) => (
        <div className="flex flex-col">
          <span className="inline-flex items-center gap-1 font-body text-body-sm text-light-on-surface">
            <Globe2 className="w-3.5 h-3.5 text-light-secondary" aria-hidden="true" />
            {row.transferRegion}
          </span>
          <span className="font-body text-body-sm text-light-on-surface-variant">
            {row.jurisdictionStatus ??
              (row.transferDisclosureFound ? 'Disclosed in notice' : 'Review jurisdiction / SCCs')}
          </span>
        </div>
      ),
    },
    {
      key: 'status',
      header: 'Status',
      align: 'right',
      render: (row) => <StatusBadge status={row.status} compact />,
    },
  ];

  return (
    <div className="flex flex-col gap-gutter-lg">
      <PageHeader
        title="GDPR Privacy & Consent Assessment"
        subtitle="Inspect privacy notices, pre-consent cookies, personal data forms, subject rights, and international transfers."
        badge={
          <span className="inline-flex items-center gap-1 px-gutter-sm py-gutter-xs rounded-full bg-light-secondary-container text-light-on-secondary-container font-body text-label-sm">
            <Gavel className="w-3.5 h-3.5" aria-hidden="true" />
            <span>EU GDPR &amp; ePrivacy Indicators</span>
          </span>
        }
      />

      <IllustrativeNotice />

      {/* Consent State Machine Summary */}
      <section className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-gutter-lg flex flex-col gap-gutter-md">
        <div className="flex flex-wrap items-center justify-between gap-gutter-sm border-b border-border-subtle pb-gutter-sm">
          <div>
            <h2 className="font-headline text-headline-md text-light-on-surface">
              Interactive Consent State Machine Results
            </h2>
            <p className="font-body text-body-sm text-light-on-surface-variant">
              Fresh Playwright browser context testing initial storage, Reject All enforcement, Accept All, withdrawal, and reload persistence.
            </p>
          </div>
          <span
            className={`px-gutter-sm py-gutter-xs rounded-full font-body text-label-sm ${
              gdprConsentTest?.executed
                ? 'bg-success-container text-on-success-container'
                : 'bg-light-surface-container text-light-on-surface-variant'
            }`}
          >
            {gdprConsentTest?.executed ? 'Browser State Machine Executed' : 'Awaiting Browser Consent Run'}
          </span>
        </div>
        {gdprConsentTest ? (
          <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-gutter-sm">
            <div className="p-gutter-sm rounded bg-light-surface-container-low">
              <div className="font-body text-body-sm text-light-on-surface-variant">Banner / Reject</div>
              <div className="font-mono text-mono-md font-bold text-light-on-surface">
                {gdprConsentTest.bannerDetected ? 'Yes' : 'No'} /{' '}
                {gdprConsentTest.rejectButtonDetected ? 'Yes' : 'No'}
              </div>
            </div>
            <div className="p-gutter-sm rounded bg-light-surface-container-low">
              <div className="font-body text-body-sm text-light-on-surface-variant">Pre-Consent Cookies</div>
              <div className="font-mono text-mono-md font-bold tabular-nums text-light-on-surface">
                {gdprConsentTest.initialCookiesCount}
              </div>
            </div>
            <div className="p-gutter-sm rounded bg-light-surface-container-low">
              <div className="font-body text-body-sm text-light-on-surface-variant">Local/Session Keys</div>
              <div className="font-mono text-mono-md font-bold tabular-nums text-light-on-surface">
                {gdprConsentTest.initialStorageKeysCount}
              </div>
            </div>
            <div className="p-gutter-sm rounded bg-light-surface-container-low">
              <div className="font-body text-body-sm text-light-on-surface-variant">Pre-Consent 3P Req</div>
              <div className="font-mono text-mono-md font-bold tabular-nums text-light-on-surface">
                {gdprConsentTest.preConsentThirdPartyCount}
              </div>
            </div>
            <div className="p-gutter-sm rounded bg-light-surface-container-low">
              <div className="font-body text-body-sm text-light-on-surface-variant">Post-Reject / Accept</div>
              <div className="font-mono text-mono-md font-bold tabular-nums text-light-on-surface">
                {gdprConsentTest.postRejectCookiesCount ?? '—'} / {gdprConsentTest.postAcceptCookiesCount ?? '—'}
              </div>
            </div>
            <div className="p-gutter-sm rounded bg-light-surface-container-low">
              <div className="font-body text-body-sm text-light-on-surface-variant">Withdraw / Reload</div>
              <div className="font-mono text-mono-md font-bold text-light-on-surface">
                {gdprConsentTest.withdrawalControlDetected ? 'Found' : 'None'} /{' '}
                {gdprConsentTest.persistedAfterReload == null
                  ? 'N/A'
                  : gdprConsentTest.persistedAfterReload
                    ? 'Persisted'
                    : 'Reset'}
              </div>
            </div>
          </div>
        ) : (
          <p className="font-body text-body-sm text-light-on-surface-variant">
            Run a GDPR scan with Cookie &amp; Tracker Inspection enabled to record real browser consent state transitions.
          </p>
        )}
      </section>

      {/* GDPR Domain Categories */}
      <section
        aria-label="GDPR Assessment Categories"
        className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-gutter-lg"
      >
        {gdprCategories.map((cat) => {
          const pct =
            cat.checksTotal > 0
              ? Math.round((cat.checksPassed / cat.checksTotal) * 100)
              : 0;
          return (
            <article
              key={cat.id}
              className="bg-light-surface-container-lowest border border-light-outline-variant border-t-4 border-t-light-secondary rounded-md p-gutter-lg flex flex-col justify-between gap-gutter-md"
            >
              <div className="flex flex-col gap-gutter-xs">
                <div className="flex items-center justify-between gap-gutter-sm">
                  <span className="font-mono text-mono-sm text-light-secondary font-bold">
                    {cat.articleRef}
                  </span>
                  <StatusBadge status={cat.status} compact />
                </div>
                <h2 className="font-headline text-headline-sm text-light-on-surface">
                  {cat.name}
                </h2>
                <p className="font-body text-body-sm text-light-on-surface-variant">
                  {cat.summary}
                </p>
              </div>
              <ProgressBar
                value={pct}
                label={`${cat.checksPassed} / ${cat.checksTotal} checks passed`}
                showPercent
                barClassName="bg-light-secondary"
              />
            </article>
          );
        })}
      </section>

      {/* Third-Party Trackers & International Transfers */}
      <section className="flex flex-col gap-gutter-md">
        <div>
          <h2 className="font-headline text-headline-md text-light-on-surface">
            Cookie, Tracker &amp; Third-Party Transfer Analysis
          </h2>
          <p className="font-body text-body-sm text-light-on-surface-variant">
            Identifies scripts and cookies observed before consent acceptance and maps cross-border endpoints.
          </p>
        </div>

        <div className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-gutter-md flex flex-col md:flex-row md:items-end gap-gutter-md">
          <div className="flex-1">
            <SearchBar
              value={search}
              onChange={setSearch}
              placeholder="Search vendors, domains, or regions..."
              ariaLabel="Search third-party trackers"
            />
          </div>
          <FilterDropdown
            label="Consent Behavior"
            value={preConsentFilter}
            onChange={setPreConsentFilter}
            options={[
              { value: 'ALL', label: 'All Trackers' },
              { value: 'PRE_CONSENT', label: 'Fired Before Consent' },
              { value: 'BLOCKED', label: 'Gated / Compliant' },
            ]}
          />
          <FilterDropdown
            label="Category"
            value={categoryFilter}
            onChange={setCategoryFilter}
            options={[
              { value: 'ALL', label: 'All Categories' },
              { value: 'Analytics', label: 'Analytics' },
              { value: 'Advertising', label: 'Advertising' },
              { value: 'Support Widget', label: 'Support Widget' },
              { value: 'CDN / Fonts', label: 'CDN / Fonts' },
              { value: 'Payment', label: 'Payment' },
            ]}
          />
        </div>

        <DataTable
          columns={columns}
          data={filteredTrackers}
          rowKey={(row) => row.id}
        />
      </section>
    </div>
  );
};
