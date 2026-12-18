import type { AssessmentStatus, SeverityLevel } from '../types/compliance';

export const ASSESSMENT_STATUS_META: Record<
  AssessmentStatus,
  { label: string; shortLabel: string; description: string }
> = {
  PASS: {
    label: 'PASS',
    shortLabel: 'Passed',
    description: 'Automated technical check observed expected safeguard or disclosure.',
  },
  FAIL: {
    label: 'FAIL',
    shortLabel: 'Failed',
    description: 'Automated check identified a missing control or exposure indicator.',
  },
  WARNING: {
    label: 'WARNING',
    shortLabel: 'Warning',
    description: 'Partial or ambiguous implementation requiring remediation review.',
  },
  MANUAL_REVIEW: {
    label: 'MANUAL_REVIEW',
    shortLabel: 'Manual Review',
    description: 'Cannot be determined automatically; requires human auditor verification.',
  },
  NOT_APPLICABLE: {
    label: 'NOT_APPLICABLE',
    shortLabel: 'N/A',
    description: 'Control or framework not included in the selected assessment scope.',
  },
  NEEDS_REVIEW: {
    label: 'NEEDS_REVIEW',
    shortLabel: 'Needs Review',
    description: 'Technical or contextual indicator requires analyst follow-up.',
  },
  NOT_TESTED: {
    label: 'NOT_TESTED',
    shortLabel: 'Not Tested',
    description: 'Control was not evaluated during this assessment run.',
  },
  ERROR: {
    label: 'ERROR',
    shortLabel: 'Error',
    description: 'Control evaluation encountered a runtime or network error.',
  },
};

export const SEVERITY_ORDER: Record<SeverityLevel, number> = {
  Critical: 0,
  High: 1,
  Medium: 2,
  Low: 3,
};
