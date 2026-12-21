import React, { useCallback, useEffect, useState } from 'react';
import { CheckCircle2, ExternalLink, Search, ShieldAlert, Trash2 } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import { ConfirmationDialog } from '../../components/common/ConfirmationDialog';
import { EmptyState } from '../../components/common/EmptyState';
import { FilterDropdown } from '../../components/common/FilterDropdown';
import { PageHeader } from '../../components/common/PageHeader';
import { Pagination } from '../../components/common/Pagination';
import { SearchBar } from '../../components/common/SearchBar';
import { ROUTES } from '../../constants/routes';
import { useAppState } from '../../context/AppStateContext';
import { useDebounce } from '../../hooks/useDebounce';
import { useDocumentTitle } from '../../hooks/useDocumentTitle';
import { authService } from '../../services/authService';
import { searchHistoryService } from '../../services/searchHistoryService';
import type { SearchHistoryItem } from '../../types/compliance';

const CATEGORY_LABELS: Record<string, string> = {
  ALL: 'All Categories',
  website_lookup: 'Website Lookup',
  scan_history: 'Scan History',
  findings: 'Findings',
  projects: 'Projects',
  hipaa_controls: 'HIPAA Controls',
  gdpr_controls: 'GDPR Controls',
  alerts: 'Alerts',
  reports: 'Reports',
  general: 'General',
};

const RETENTION_LABELS: Record<string, string> = {
  '0': 'Keep history until manually deleted',
  '7': 'Automatically delete entries older than 7 days',
  '30': 'Automatically delete entries older than 30 days',
  '90': 'Automatically delete entries older than 90 days',
};

export const SearchHistoryPage: React.FC = () => {
  useDocumentTitle('Search History');
  const navigate = useNavigate();
  const { refreshAuthUser } = useAppState();

  const [items, setItems] = useState<SearchHistoryItem[]>([]);
  const [total, setTotal] = useState(0);
  const [totalPages, setTotalPages] = useState(1);
  const [retentionDays, setRetentionDays] = useState<number | null>(null);
  const [loading, setLoading] = useState(true);

  const [searchText, setSearchText] = useState('');
  const debouncedSearch = useDebounce(searchText, 220);
  const [category, setCategory] = useState('ALL');
  const [dateFrom, setDateFrom] = useState('');
  const [dateTo, setDateTo] = useState('');
  const [sortOrder, setSortOrder] = useState<'newest' | 'oldest'>('newest');
  const [page, setPage] = useState(1);

  const [deleteTarget, setDeleteTarget] = useState<SearchHistoryItem | null>(null);
  const [clearDialogOpen, setClearDialogOpen] = useState(false);
  const [clearMode, setClearMode] = useState<'all' | 'last7' | 'last30' | 'range'>('all');
  const [clearDateFrom, setClearDateFrom] = useState('');
  const [clearDateTo, setClearDateTo] = useState('');
  const [isMutating, setIsMutating] = useState(false);

  const [feedback, setFeedback] = useState<{ type: 'success' | 'error'; text: string } | null>(null);

  const loadHistory = useCallback(async () => {
    setLoading(true);
    try {
      const res = await searchHistoryService.listHistory({
        q: debouncedSearch.trim() || undefined,
        category,
        dateFrom: dateFrom || undefined,
        dateTo: dateTo || undefined,
        sort: sortOrder,
        page,
        pageSize: 12,
      });
      setItems(res.items);
      setTotal(res.total);
      setTotalPages(res.total_pages);
      setRetentionDays(res.retention_days ?? null);
    } catch (err) {
      setFeedback({
        type: 'error',
        text: err instanceof Error ? err.message : 'Unable to load search history.',
      });
    } finally {
      setLoading(false);
    }
  }, [debouncedSearch, category, dateFrom, dateTo, sortOrder, page]);

  useEffect(() => {
    void loadHistory();
  }, [loadHistory]);

  const handleRetentionChange = async (nextVal: string) => {
    setFeedback(null);
    try {
      const numeric = Number(nextVal) as 0 | 7 | 30 | 90;
      await authService.updateProfile({ search_history_retention_days: numeric });
      await refreshAuthUser();
      await loadHistory();
      setFeedback({
        type: 'success',
        text: `Search history retention policy updated: ${RETENTION_LABELS[nextVal] ?? ''}.`,
      });
    } catch (err) {
      setFeedback({
        type: 'error',
        text: err instanceof Error ? err.message : 'Failed to update retention setting.',
      });
    }
  };

  const handleDeleteSingle = async () => {
    if (!deleteTarget) return;
    setIsMutating(true);
    setFeedback(null);
    try {
      await searchHistoryService.deleteEntry(deleteTarget.id);
      setDeleteTarget(null);
      await loadHistory();
      setFeedback({ type: 'success', text: 'Search history record deleted.' });
    } catch (err) {
      setFeedback({
        type: 'error',
        text: err instanceof Error ? err.message : 'Failed to delete search history entry.',
      });
      setDeleteTarget(null);
    } finally {
      setIsMutating(false);
    }
  };

  const handleConfirmClear = async () => {
    setIsMutating(true);
    setFeedback(null);
    try {
      let res: { deleted_count: number; message: string };
      if (clearMode === 'last7') {
        res = await searchHistoryService.clearHistory({ lastDays: 7 });
      } else if (clearMode === 'last30') {
        res = await searchHistoryService.clearHistory({ lastDays: 30 });
      } else if (clearMode === 'range') {
        res = await searchHistoryService.clearHistory({
          dateFrom: clearDateFrom || undefined,
          dateTo: clearDateTo || undefined,
        });
      } else {
        res = await searchHistoryService.clearHistory();
      }
      setClearDialogOpen(false);
      setPage(1);
      await loadHistory();
      setFeedback({ type: 'success', text: res.message });
    } catch (err) {
      setClearDialogOpen(false);
      setFeedback({
        type: 'error',
        text: err instanceof Error ? err.message : 'Failed to clear search history.',
      });
    } finally {
      setIsMutating(false);
    }
  };

  const activeRetentionKey = retentionDays ? String(retentionDays) : '0';

  return (
    <div className="flex flex-col gap-gutter-lg">
      <PageHeader
        title="Search History"
        subtitle="Review, filter, export-navigate, or clear your personal search and website lookup history."
        actions={
          <button
            type="button"
            onClick={() => setClearDialogOpen(true)}
            className="inline-flex items-center gap-1.5 px-gutter-md py-gutter-sm rounded bg-light-error text-light-on-error font-body text-label-md hover:opacity-95"
          >
            <Trash2 className="w-4 h-4" aria-hidden="true" />
            <span>Clear Search History</span>
          </button>
        }
      />

      {feedback ? (
        <div
          role={feedback.type === 'error' ? 'alert' : 'status'}
          className={`px-gutter-md py-gutter-sm rounded flex items-center gap-2 font-body text-body-md ${
            feedback.type === 'success'
              ? 'bg-success-container text-on-success-container'
              : 'bg-light-error-container text-light-on-error-container'
          }`}
        >
          {feedback.type === 'success' ? (
            <CheckCircle2 className="w-4 h-4 shrink-0" />
          ) : (
            <ShieldAlert className="w-4 h-4 shrink-0" />
          )}
          <span>{feedback.text}</span>
        </div>
      ) : null}

      {/* Retention Policy Banner */}
      <section className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-gutter-md flex flex-wrap items-center justify-between gap-gutter-md">
        <div className="flex flex-col gap-0.5">
          <div className="font-body text-label-md text-light-on-surface">
            Active Retention Policy: {RETENTION_LABELS[activeRetentionKey] ?? 'Custom'}
          </div>
          <div className="font-body text-body-sm text-light-on-surface-variant">
            Clearing or expiring search history never deletes projects, scans, findings, evidence, or compliance reports.
          </div>
        </div>
        <div className="flex items-center gap-2">
          <label htmlFor="retention-select" className="font-body text-label-sm text-light-on-surface-variant">
            Retention:
          </label>
          <select
            id="retention-select"
            value={activeRetentionKey}
            onChange={(e) => void handleRetentionChange(e.target.value)}
            className="px-3 py-1.5 rounded border border-light-outline-variant bg-light-surface-container-lowest font-body text-body-sm text-light-on-surface"
          >
            <option value="0">Keep until manually deleted</option>
            <option value="7">Auto-delete after 7 days</option>
            <option value="30">Auto-delete after 30 days</option>
            <option value="90">Auto-delete after 90 days</option>
          </select>
        </div>
      </section>

      {/* Filters */}
      <section className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-gutter-md flex flex-col gap-gutter-md">
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-5 gap-gutter-md items-end">
          <div className="xl:col-span-2">
            <SearchBar
              value={searchText}
              onChange={(val) => {
                setSearchText(val);
                setPage(1);
              }}
              placeholder="Search your saved queries or target URLs..."
            />
          </div>
          <FilterDropdown
            label="Category"
            value={category}
            onChange={(val) => {
              setCategory(val);
              setPage(1);
            }}
            options={Object.entries(CATEGORY_LABELS).map(([value, label]) => ({ value, label }))}
          />
          <FilterDropdown
            label="Sort Order"
            value={sortOrder}
            onChange={(val) => {
              setSortOrder(val as 'newest' | 'oldest');
              setPage(1);
            }}
            options={[
              { value: 'newest', label: 'Newest First' },
              { value: 'oldest', label: 'Oldest First' },
            ]}
          />
          <div className="flex gap-2">
            <div className="flex flex-col gap-1 flex-1">
              <label htmlFor="sh-from" className="font-body text-label-sm text-light-on-surface-variant">
                From
              </label>
              <input
                id="sh-from"
                type="date"
                value={dateFrom}
                onChange={(e) => {
                  setDateFrom(e.target.value);
                  setPage(1);
                }}
                className="px-2 py-1.5 rounded border border-light-outline-variant bg-light-surface-container-lowest font-mono text-mono-sm"
              />
            </div>
            <div className="flex flex-col gap-1 flex-1">
              <label htmlFor="sh-to" className="font-body text-label-sm text-light-on-surface-variant">
                To
              </label>
              <input
                id="sh-to"
                type="date"
                value={dateTo}
                onChange={(e) => {
                  setDateTo(e.target.value);
                  setPage(1);
                }}
                className="px-2 py-1.5 rounded border border-light-outline-variant bg-light-surface-container-lowest font-mono text-mono-sm"
              />
            </div>
          </div>
        </div>
      </section>

      {/* Results Table */}
      <section className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-gutter-md flex flex-col gap-gutter-md">
        {loading ? (
          <p className="font-body text-body-sm text-light-on-surface-variant py-gutter-md text-center">
            Loading search history...
          </p>
        ) : items.length === 0 ? (
          <EmptyState
            icon={<Search className="w-6 h-6" />}
            title="No search history entries"
            description="Searches across scans, findings, controls, and website lookups will appear here for your account."
          />
        ) : (
          <>
            <div className="overflow-x-auto">
              <table className="w-full text-left border-collapse">
                <thead>
                  <tr className="border-b border-border-subtle font-body text-label-sm text-light-on-surface-variant uppercase">
                    <th className="py-2 pr-4">Query / Target Reference</th>
                    <th className="py-2 pr-4">Category</th>
                    <th className="py-2 pr-4">Date &amp; Time</th>
                    <th className="py-2 pr-4">Linked Resource</th>
                    <th className="py-2 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border-subtle font-body text-body-sm">
                  {items.map((item) => (
                    <tr key={item.id}>
                      <td className="py-2.5 pr-4 font-mono text-mono-sm text-light-on-surface break-all">
                        {item.query}
                      </td>
                      <td className="py-2.5 pr-4">
                        <span className="px-2 py-0.5 rounded bg-light-surface-container text-light-on-surface-variant text-xs font-semibold">
                          {CATEGORY_LABELS[item.category] ?? item.category}
                        </span>
                      </td>
                      <td className="py-2.5 pr-4 font-mono text-mono-sm text-light-on-surface-variant">
                        {item.created_at.slice(0, 19).replace('T', ' ')} UTC
                      </td>
                      <td className="py-2.5 pr-4">
                        <div className="flex items-center gap-2">
                          {item.scan_id ? (
                            <button
                              type="button"
                              onClick={() => navigate(`${ROUTES.FINDINGS}?scanId=${encodeURIComponent(item.scan_id!)}`)}
                              className="inline-flex items-center gap-1 text-light-tertiary hover:underline font-mono text-mono-sm"
                            >
                              <span>{item.scan_id}</span>
                              <ExternalLink className="w-3 h-3" />
                            </button>
                          ) : null}
                          {item.project_id ? (
                            <button
                              type="button"
                              onClick={() => navigate(ROUTES.PROJECTS)}
                              className="inline-flex items-center gap-1 text-light-secondary hover:underline font-mono text-mono-sm"
                            >
                              <span>{item.project_id}</span>
                              <ExternalLink className="w-3 h-3" />
                            </button>
                          ) : null}
                          {!item.scan_id && !item.project_id ? (
                            <span className="text-light-on-surface-variant">-</span>
                          ) : null}
                        </div>
                      </td>
                      <td className="py-2.5 text-right">
                        <button
                          type="button"
                          aria-label={`Delete search history entry ${item.query}`}
                          onClick={() => setDeleteTarget(item)}
                          className="inline-flex items-center gap-1 px-2 py-1 rounded border border-light-outline-variant text-light-error hover:bg-light-error-container text-xs"
                        >
                          <Trash2 className="w-3.5 h-3.5" />
                          <span>Delete</span>
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <Pagination
              currentPage={page}
              totalPages={totalPages}
              totalItems={total}
              pageSize={12}
              onPageChange={setPage}
            />
          </>
        )}
      </section>

      {/* Single Delete Dialog */}
      <ConfirmationDialog
        open={Boolean(deleteTarget)}
        title="Delete Search History Entry"
        description={`Remove "${deleteTarget?.query ?? ''}" from your saved search history? Projects, scans, and findings will not be affected.`}
        confirmLabel={isMutating ? 'Deleting...' : 'Delete Record'}
        tone="danger"
        onCancel={() => setDeleteTarget(null)}
        onConfirm={() => void handleDeleteSingle()}
      />

      {/* Clear History Dialog */}
      <ConfirmationDialog
        open={clearDialogOpen}
        title="Clear Search History"
        description="This permanently removes your saved search-history records for the selected timeframe. Your projects, scans, findings, evidence, and reports will remain intact."
        confirmLabel={isMutating ? 'Clearing...' : 'Confirm Clear'}
        tone="danger"
        onCancel={() => setClearDialogOpen(false)}
        onConfirm={() => void handleConfirmClear()}
      >
        <div className="flex flex-col gap-2 font-body text-body-sm text-light-on-surface">
          <label className="flex items-center gap-2">
            <input
              type="radio"
              name="clear-scope"
              checked={clearMode === 'all'}
              onChange={() => setClearMode('all')}
            />
            <span>Clear all search history</span>
          </label>
          <label className="flex items-center gap-2">
            <input
              type="radio"
              name="clear-scope"
              checked={clearMode === 'last7'}
              onChange={() => setClearMode('last7')}
            />
            <span>Clear last 7 days</span>
          </label>
          <label className="flex items-center gap-2">
            <input
              type="radio"
              name="clear-scope"
              checked={clearMode === 'last30'}
              onChange={() => setClearMode('last30')}
            />
            <span>Clear last 30 days</span>
          </label>
          <label className="flex items-center gap-2">
            <input
              type="radio"
              name="clear-scope"
              checked={clearMode === 'range'}
              onChange={() => setClearMode('range')}
            />
            <span>Clear selected date range</span>
          </label>
          {clearMode === 'range' ? (
            <div className="grid grid-cols-2 gap-2 pl-6">
              <input
                type="date"
                aria-label="Clear from date"
                value={clearDateFrom}
                onChange={(e) => setClearDateFrom(e.target.value)}
                className="px-2 py-1 rounded border border-light-outline-variant font-mono text-mono-sm"
              />
              <input
                type="date"
                aria-label="Clear to date"
                value={clearDateTo}
                onChange={(e) => setClearDateTo(e.target.value)}
                className="px-2 py-1 rounded border border-light-outline-variant font-mono text-mono-sm"
              />
            </div>
          ) : null}
        </div>
      </ConfirmationDialog>
    </div>
  );
};
