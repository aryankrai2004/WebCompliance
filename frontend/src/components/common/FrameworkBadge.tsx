import React from 'react';
import type { Framework } from '../../types/compliance';

interface FrameworkBadgeProps {
  framework: Framework;
}

export const FrameworkBadge: React.FC<FrameworkBadgeProps> = ({ framework }) => {
  if (framework === 'HIPAA') {
    return (
      <span className="inline-flex items-center px-gutter-sm py-gutter-xs rounded-full bg-light-tertiary-container text-light-on-tertiary-container font-body text-label-sm whitespace-nowrap">
        HIPAA
      </span>
    );
  }
  if (framework === 'GDPR') {
    return (
      <span className="inline-flex items-center px-gutter-sm py-gutter-xs rounded-full bg-light-secondary-container text-light-on-secondary-container font-body text-label-sm whitespace-nowrap">
        GDPR
      </span>
    );
  }
  return (
    <span className="inline-flex items-center px-gutter-sm py-gutter-xs rounded-full bg-light-surface-container-high text-light-on-surface font-body text-label-sm whitespace-nowrap">
      HIPAA + GDPR
    </span>
  );
};
