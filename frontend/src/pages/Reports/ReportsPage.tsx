import React, { useEffect, useMemo, useState } from 'react';
import { FilePlus2, FileText } from 'lucide-react';
import { useSearchParams } from 'react-router-dom';
import { useAppState } from '../../context/AppStateContext';
import { useDebounce } from '../../hooks/useDebounce';
import { useDocumentTitle } from '../../hooks/useDocumentTitle';
import { useRecordSearch } from '../../hooks/useRecordSearch';
import type { Framework } from '../../types/compliance';
import { FilterDropdown } from '../../components/common/FilterDropdown';
import { FormInput } from '../../components/common/FormInput';
import { FormSelect } from '../../components/common/FormSelect';
import { FrameworkBadge } from '../../components/common/FrameworkBadge';
import { IllustrativeNotice } from '../../components/common/IllustrativeNotice';
import { PageHeader } from '../../components/common/PageHeader';
import { SearchBar } from '../../components/common/SearchBar';
import { ReportPreview } from '../../components/reports/ReportPreview';

export const ReportsPage: React.FC = () => {
  useDocumentTitle('Reports');
  const [searchParams] = useSearchParams();
  const requestedScanId = searchParams.get('scanId') ?? '';

  const { reports, scans, findings, generateReport } = useAppState();

  const [frameworkFilter, setFrameworkFilter] = useState('ALL');
  const [search, setSearch] = useState('');
  const debouncedSearch = useDebounce(search, 180);
  const historySearch = useDebounce(search, 600);
  useRecordSearch(historySearch, 'reports');

  const [selectedReportId, setSelectedReportId] = useState<string>(reports[0]?.id ?? '');

  // Generator Form State
  const [genScanId, setGenScanId] = useState<string>(
    requestedScanId || scans[0]?.id || '',
  );
  const [genFramework, setGenFramework] = useState<Framework>('BOTH');
  const [genTitle, setGenTitle] = useState('');

  useEffect(() => {
    const firstScan = scans[0];
    const firstReport = reports[0];
    if (requestedScanId) {
      setGenScanId(requestedScanId);
      const match = reports.find((r) => r.scanId === requestedScanId);
      if (match) {
        setSelectedReportId(match.id);
      }
    } else if (!genScanId && firstScan) {
      setGenScanId(firstScan.id);
    }
    if (!selectedReportId && firstReport) {
      setSelectedReportId(firstReport.id);
    }
  }, [requestedScanId, reports, scans, genScanId, selectedReportId]);

  const filteredReports = useMemo(() => {
    const q = debouncedSearch.trim().toLowerCase();
    return reports.filter((r) => {
      if (frameworkFilter !== 'ALL' && r.framework !== frameworkFilter) return false;
      if (
        q &&
        !r.title.toLowerCase().includes(q) &&
        !r.id.toLowerCase().includes(q) &&
        !r.scanId.toLowerCase().includes(q) &&
        !r.targetUrl.toLowerCase().includes(q)
      ) {
        return false;
      }
      return true;
    });
  }, [reports, frameworkFilter, debouncedSearch]);

  const activeReport = useMemo(
    () =>
      filteredReports.find((r) => r.id === selectedReportId) ??
      filteredReports[0] ??
      null,
    [filteredReports, selectedReportId],
  );

  const handleGenerate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!genScanId) return;
    const created = await generateReport({
      scanId: genScanId,
      framework: genFramework,
      title: genTitle,
    });
    if (created) {
      setSelectedReportId(created.id);
      setGenTitle('');
    }
  };

  return (
    <div className="flex flex-col gap-gutter-lg">
      <PageHeader
        title="Assessment Reports"
        subtitle="Generate, preview, and export HIPAA, GDPR, and combined compliance assessment reports locally."
      />

      <IllustrativeNotice message="Reports built from illustrative sample scans are clearly labeled. Export actions generate local files directly in your browser without external uploads." />

      {/* Report Generation Form */}
      <form
        onSubmit={handleGenerate}
        className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-gutter-lg flex flex-col gap-gutter-md"
      >
        <div className="flex items-center gap-gutter-sm border-b border-border-subtle pb-gutter-sm">
          <FilePlus2 className="w-5 h-5 text-light-primary" aria-hidden="true" />
          <h2 className="font-headline text-headline-sm text-light-on-surface">
            Generate New Local Report
          </h2>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-4 gap-gutter-md items-end">
          <FormSelect
            label="Source Scan"
            value={genScanId}
            onChange={(e) => setGenScanId(e.target.value)}
            options={scans.map((s) => ({
              value: s.id,
              label: `${s.id} — ${s.domain}`,
            }))}
          />
          <FormSelect
            label="Report Scope"
            value={genFramework}
            onChange={(e) => setGenFramework(e.target.value as Framework)}
            options={[
              { value: 'BOTH', label: 'Combined (HIPAA + GDPR)' },
              { value: 'HIPAA', label: 'HIPAA Only' },
              { value: 'GDPR', label: 'GDPR Only' },
            ]}
          />
          <FormInput
            label="Report Title (Optional)"
            value={genTitle}
            placeholder="e.g., Q4 Executive Compliance Brief"
            onChange={(e) => setGenTitle(e.target.value)}
          />
          <button
            type="submit"
            className="w-full inline-flex items-center justify-center gap-gutter-xs px-gutter-md py-gutter-sm rounded bg-light-primary text-light-on-primary font-body text-label-lg hover:bg-light-primary-container transition-colors duration-state-change"
          >
            <FileText className="w-4 h-4" aria-hidden="true" />
            <span>Generate Report</span>
          </button>
        </div>
      </form>

      {/* Master-Detail Reports Layout */}
      <section className="grid grid-cols-1 xl:grid-cols-3 gap-gutter-lg items-start">
        {/* Left List */}
        <div className="xl:col-span-1 flex flex-col gap-gutter-md">
          <div className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-gutter-md flex flex-col gap-gutter-sm">
            <SearchBar
              value={search}
              onChange={setSearch}
              placeholder="Filter reports..."
              ariaLabel="Filter reports"
            />
            <FilterDropdown
              label="Framework"
              value={frameworkFilter}
              onChange={setFrameworkFilter}
              options={[
                { value: 'ALL', label: 'All Reports' },
                { value: 'BOTH', label: 'Combined HIPAA & GDPR' },
                { value: 'HIPAA', label: 'HIPAA Reports' },
                { value: 'GDPR', label: 'GDPR Reports' },
              ]}
            />
          </div>

          <div className="flex flex-col gap-gutter-sm">
            {filteredReports.map((report) => {
              const selected = activeReport?.id === report.id;
              return (
                <button
                  key={report.id}
                  type="button"
                  onClick={() => setSelectedReportId(report.id)}
                  className={`text-left p-gutter-md rounded-md border transition-colors duration-state-change flex flex-col gap-gutter-xs ${
                    selected
                      ? 'bg-light-surface-container-lowest border-2 border-light-primary'
                      : 'bg-light-surface-container-lowest border-light-outline-variant hover:bg-light-surface-container-low'
                  }`}
                >
                  <div className="flex items-center justify-between gap-gutter-xs w-full">
                    <span className="font-mono text-mono-sm text-light-tertiary font-bold">
                      {report.id}
                    </span>
                    <FrameworkBadge framework={report.framework} />
                  </div>
                  <div className="font-body text-label-md text-light-on-surface">
                    {report.title}
                  </div>
                  <div className="font-mono text-mono-sm text-light-on-surface-variant">
                    {report.generatedAt} · {report.totalFindings} findings
                  </div>
                </button>
              );
            })}
          </div>
        </div>

        {/* Right Preview */}
        <div className="xl:col-span-2">
          <ReportPreview report={activeReport} findings={findings} />
        </div>
      </section>
    </div>
  );
};
