import React from 'react';
import type { SeverityLevel } from '../../types/compliance';

interface SeverityBadgeProps {
  severity: SeverityLevel;
}

const SEVERITY_STYLES: Record<SeverityLevel, string> = {
  Critical: 'bg-light-error-container text-light-on-error-container border border-light-error/20',
  High: 'bg-light-primary text-light-on-primary',
  Medium: 'bg-warning-container text-on-warning-container',
  Low: 'bg-light-secondary-container text-light-on-secondary-container',
};

export const SeverityBadge: React.FC<SeverityBadgeProps> = ({ severity }) => {
  return (
    <span
      className={`inline-flex items-center px-gutter-sm py-gutter-xs rounded-full font-body text-label-sm whitespace-nowrap ${SEVERITY_STYLES[severity]}`}
    >
      {severity}
    </span>
  );
};
