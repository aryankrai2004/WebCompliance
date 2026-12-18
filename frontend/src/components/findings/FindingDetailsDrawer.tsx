import React, { useEffect, useState } from 'react';
import { Download, ExternalLink, History, MessageSquare } from 'lucide-react';
import { governanceService } from '../../services/governanceService';
import type {
  Finding,
  FindingComment,
  FindingHistoryItem,
  FindingLifecycleStatus,
} from '../../types/compliance';
import { exportAsJson } from '../../utils/exporters';
import { DetailsDrawer } from '../common/DetailsDrawer';
import { FrameworkBadge } from '../common/FrameworkBadge';
import { SeverityBadge } from '../common/SeverityBadge';
import { StatusBadge } from '../common/StatusBadge';

interface FindingDetailsDrawerProps {
  finding: Finding | null;
  onClose: () => void;
  onStatusChange: (findingId: string, status: FindingLifecycleStatus) => void;
}

const LIFECYCLE_OPTIONS: FindingLifecycleStatus[] = [
  'Open',
  'In Review',
  'Resolved',
  'Accepted Risk',
];

export const FindingDetailsDrawer: React.FC<FindingDetailsDrawerProps> = ({
  finding,
  onClose,
  onStatusChange,
}) => {
  const [comments, setComments] = useState<FindingComment[]>([]);
  const [history, setHistory] = useState<FindingHistoryItem[]>([]);
  const [authorName, setAuthorName] = useState('Compliance Reviewer');
  const [commentText, setCommentText] = useState('');
  const [commentError, setCommentError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    if (!finding) {
      setComments([]);
      setHistory([]);
      return;
    }
    void Promise.all([
      governanceService.listFindingComments(finding.id).catch(() => []),
      governanceService.listFindingHistory(finding.id).catch(() => []),
    ]).then(([c, h]) => {
      if (active) {
        setComments(c);
        setHistory(h);
      }
    });
    return () => {
      active = false;
    };
  }, [finding?.id]);

  if (!finding) return null;

  const handleAddComment = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!commentText.trim()) return;
    setCommentError(null);
    try {
      const added = await governanceService.addFindingComment(finding.id, {
        authorName: authorName.trim() || 'Reviewer',
        comment: commentText.trim(),
      });
      setComments((prev) => [added, ...prev]);
      setCommentText('');
    } catch (err) {
      setCommentError(err instanceof Error ? err.message : 'Unable to post comment.');
    }
  };

  return (
    <DetailsDrawer
      open={Boolean(finding)}
      onClose={onClose}
      title={finding.title}
      subtitle={`${finding.id} · Scan ${finding.scanId}`}
      headerBadge={
        <div className="flex items-center gap-gutter-xs flex-wrap">
          <FrameworkBadge framework={finding.framework} />
          <SeverityBadge severity={finding.severity} />
          <StatusBadge status={finding.assessmentStatus} />
          {finding.retestStatus ? (
            <span className="px-2 py-0.5 rounded-full bg-light-surface-container text-light-on-surface font-mono text-mono-sm">
              Retest: {finding.retestStatus}
            </span>
          ) : null}
        </div>
      }
      footer={
        <>
          <button
            type="button"
            onClick={() => exportAsJson(`evidence-${finding.id}`, finding)}
            className="inline-flex items-center gap-gutter-xs px-gutter-md py-gutter-sm rounded border border-light-outline-variant bg-light-surface-container-lowest font-body text-label-md text-light-on-surface hover:bg-light-surface-container transition-colors duration-state-change"
          >
            <Download className="w-4 h-4" aria-hidden="true" />
            <span>Export Evidence (JSON)</span>
          </button>
          <button
            type="button"
            onClick={onClose}
            className="px-gutter-md py-gutter-sm rounded bg-light-primary text-light-on-primary font-body text-label-md hover:bg-light-primary-container transition-colors duration-state-change"
          >
            Done
          </button>
        </>
      }
    >
      {/* Metadata Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-gutter-md p-gutter-md rounded bg-light-surface-container-low border border-border-subtle">
        <div>
          <div className="font-body text-label-sm text-light-on-surface-variant">
            Control Reference
          </div>
          <div className="font-mono text-mono-md text-light-tertiary font-bold">
            {finding.controlReference}
          </div>
        </div>
        <div>
          <div className="font-body text-label-sm text-light-on-surface-variant">
            Confidence &amp; Review
          </div>
          <div className="font-body text-body-md text-light-on-surface">
            {finding.confidence} confidence ·{' '}
            {finding.manualReviewRequired ? 'Manual review required' : 'Automated indicator'}
          </div>
        </div>
        <div className="sm:col-span-2">
          <div className="font-body text-label-sm text-light-on-surface-variant">
            Affected URL
          </div>
          <div className="font-mono text-mono-sm text-light-on-surface break-all flex items-center gap-1.5">
            <span>{finding.affectedUrl}</span>
            <ExternalLink className="w-3.5 h-3.5 text-light-on-surface-variant shrink-0" aria-hidden="true" />
          </div>
        </div>
      </div>

      {/* Description */}
      <section className="flex flex-col gap-gutter-xs">
        <h3 className="font-headline text-headline-sm text-light-on-surface">Description</h3>
        <p className="font-body text-body-md text-light-on-surface-variant">
          {finding.description}
        </p>
      </section>

      {/* Evidence (Rendered strictly as safe text, never innerHTML) */}
      <section className="flex flex-col gap-gutter-xs">
        <h3 className="font-headline text-headline-sm text-light-on-surface">
          Redacted Technical Evidence
        </h3>
        <pre className="p-gutter-md rounded bg-light-surface-container-low border border-light-outline-variant font-mono text-mono-sm text-light-on-surface whitespace-pre-wrap break-words">
          {finding.evidenceSummary}
        </pre>
      </section>

      {/* Remediation */}
      <section className="flex flex-col gap-gutter-xs">
        <h3 className="font-headline text-headline-sm text-light-on-surface">
          Recommended Remediation
        </h3>
        <p className="font-body text-body-md text-light-on-surface bg-light-secondary-container/40 border border-light-secondary/20 rounded p-gutter-md">
          {finding.remediation}
        </p>
      </section>

      {/* Workflow Lifecycle Status */}
      <section className="flex flex-col gap-gutter-xs">
        <label className="flex flex-col gap-gutter-xs">
          <span className="font-headline text-headline-sm text-light-on-surface">
            Review Status
          </span>
          <select
            value={finding.lifecycleStatus}
            onChange={(e) =>
              onStatusChange(finding.id, e.target.value as FindingLifecycleStatus)
            }
            className="w-full sm:w-64 px-gutter-md py-gutter-sm bg-light-surface-container-lowest border border-light-outline-variant rounded font-body text-body-md text-light-on-surface focus:border-light-secondary focus:ring-1 focus:ring-light-secondary"
          >
            {LIFECYCLE_OPTIONS.map((opt) => (
              <option key={opt} value={opt}>
                {opt}
              </option>
            ))}
          </select>
        </label>
      </section>

      {/* Reviewer Comments */}
      <section className="flex flex-col gap-gutter-sm border-t border-border-subtle pt-gutter-md">
        <div className="flex items-center gap-1.5">
          <MessageSquare className="w-4 h-4 text-light-secondary" aria-hidden="true" />
          <h3 className="font-headline text-headline-sm text-light-on-surface">
            Reviewer Comments ({comments.length})
          </h3>
        </div>
        <form onSubmit={(e) => void handleAddComment(e)} className="flex flex-col gap-gutter-xs">
          <div className="flex flex-col sm:flex-row gap-gutter-xs">
            <input
              type="text"
              value={authorName}
              onChange={(e) => setAuthorName(e.target.value)}
              placeholder="Reviewer name"
              className="sm:w-44 px-gutter-sm py-gutter-xs rounded border border-light-outline-variant bg-light-surface-container-lowest font-body text-body-sm"
            />
            <input
              type="text"
              value={commentText}
              onChange={(e) => setCommentText(e.target.value)}
              placeholder="Add compliance verification or remediation note..."
              className="flex-1 px-gutter-sm py-gutter-xs rounded border border-light-outline-variant bg-light-surface-container-lowest font-body text-body-sm"
            />
            <button
              type="submit"
              className="px-gutter-md py-gutter-xs rounded bg-light-secondary text-light-on-secondary font-body text-label-md hover:bg-light-secondary/90"
            >
              Add Note
            </button>
          </div>
          {commentError ? (
            <p className="font-body text-body-sm text-light-error">{commentError}</p>
          ) : null}
        </form>
        {comments.length > 0 ? (
          <ul className="flex flex-col gap-gutter-xs">
            {comments.map((c) => (
              <li
                key={c.id}
                className="p-gutter-sm rounded bg-light-surface-container-low border border-border-subtle flex flex-col gap-0.5"
              >
                <div className="flex items-center justify-between text-body-sm">
                  <span className="font-body font-bold text-light-on-surface">{c.authorName}</span>
                  <span className="font-mono text-mono-sm text-light-on-surface-variant">
                    {c.createdAt}
                  </span>
                </div>
                <p className="font-body text-body-sm text-light-on-surface-variant">{c.comment}</p>
              </li>
            ))}
          </ul>
        ) : (
          <p className="font-body text-body-sm text-light-on-surface-variant">
            No reviewer comments recorded for this finding yet.
          </p>
        )}
      </section>

      {/* Audit / Lifecycle History */}
      <section className="flex flex-col gap-gutter-xs border-t border-border-subtle pt-gutter-md">
        <div className="flex items-center gap-1.5">
          <History className="w-4 h-4 text-light-tertiary" aria-hidden="true" />
          <h3 className="font-headline text-headline-sm text-light-on-surface">
            Finding History ({history.length})
          </h3>
        </div>
        {history.length === 0 ? (
          <p className="font-body text-body-sm text-light-on-surface-variant">
            No status transitions recorded.
          </p>
        ) : (
          <ul className="flex flex-col gap-gutter-xs">
            {history.map((h) => (
              <li
                key={h.id}
                className="p-gutter-xs px-gutter-sm rounded bg-light-surface-container-low border border-border-subtle font-body text-body-sm flex items-center justify-between gap-gutter-sm"
              >
                <span>
                  <strong className="font-mono text-mono-sm">{h.eventType}</strong>: {h.previousValue}{' '}
                  → {h.newValue} {h.notes ? `(${h.notes})` : ''}
                </span>
                <span className="font-mono text-mono-sm text-light-on-surface-variant shrink-0">
                  {h.timestamp}
                </span>
              </li>
            ))}
          </ul>
        )}
      </section>
    </DetailsDrawer>
  );
};
