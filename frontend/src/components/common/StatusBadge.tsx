import React from 'react';
import type { AssessmentStatus, ScanExecutionStatus } from '../../types/compliance';

interface StatusBadgeProps {
  status: AssessmentStatus | ScanExecutionStatus;
  compact?: boolean;
}

const ASSESSMENT_STYLES: Record<AssessmentStatus, { bg: string; text: string; label: string }> = {
  PASS: {
    bg: 'bg-success-container',
    text: 'text-on-success-container',
    label: 'PASS',
  },
  FAIL: {
    bg: 'bg-light-error-container',
    text: 'text-light-on-error-container',
    label: 'FAIL',
  },
  WARNING: {
    bg: 'bg-warning-container',
    text: 'text-on-warning-container',
    label: 'WARNING',
  },
  NEEDS_REVIEW: {
    bg: 'bg-warning-container',
    text: 'text-on-warning-container',
    label: 'NEEDS_REVIEW',
  },
  MANUAL_REVIEW: {
    bg: 'bg-light-tertiary-container',
    text: 'text-light-on-tertiary-container',
    label: 'MANUAL_REVIEW',
  },
  NOT_TESTED: {
    bg: 'bg-light-surface-container',
    text: 'text-light-on-surface-variant',
    label: 'NOT_TESTED',
  },
  NOT_APPLICABLE: {
    bg: 'bg-light-surface-container',
    text: 'text-light-on-surface-variant',
    label: 'NOT_APPLICABLE',
  },
  ERROR: {
    bg: 'bg-light-error-container',
    text: 'text-light-on-error-container',
    label: 'ERROR',
  },
};

const EXECUTION_STYLES: Record<ScanExecutionStatus, { bg: string; text: string; label: string }> = {
  idle: {
    bg: 'bg-light-surface-container',
    text: 'text-light-on-surface-variant',
    label: 'Idle',
  },
  running: {
    bg: 'bg-info-container',
    text: 'text-on-info-container',
    label: 'Running',
  },
  paused: {
    bg: 'bg-warning-container',
    text: 'text-on-warning-container',
    label: 'Paused',
  },
  completed: {
    bg: 'bg-success-container',
    text: 'text-on-success-container',
    label: 'Completed',
  },
  cancelled: {
    bg: 'bg-light-surface-container-high',
    text: 'text-light-on-surface-variant',
    label: 'Cancelled',
  },
  failed: {
    bg: 'bg-light-error-container',
    text: 'text-light-on-error-container',
    label: 'Failed',
  },
};

export const StatusBadge: React.FC<StatusBadgeProps> = ({ status, compact = false }) => {
  const style =
    status in ASSESSMENT_STYLES
      ? ASSESSMENT_STYLES[status as AssessmentStatus]
      : EXECUTION_STYLES[status as ScanExecutionStatus];

  return (
    <span
      className={`inline-flex items-center gap-gutter-xs rounded-full font-body text-label-sm whitespace-nowrap ${
        compact ? 'px-2 py-0.5' : 'px-gutter-sm py-gutter-xs'
      } ${style.bg} ${style.text}`}
    >
      {style.label}
    </span>
  );
};
