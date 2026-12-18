import React from 'react';
import { Info } from 'lucide-react';
import { apiConfig } from '../../services/apiClient';

interface IllustrativeNoticeProps {
  message?: string;
  forceShow?: boolean;
}

export const IllustrativeNotice: React.FC<IllustrativeNoticeProps> = ({
  message = 'Illustrative sample assessment data shown below. Automated technical checks assist compliance review and do not constitute formal HIPAA or GDPR certification.',
  forceShow = false,
}) => {
  if (!apiConfig.useMockData && !forceShow) {
    return null;
  }

  return (
    <div className="px-gutter-md py-gutter-sm rounded bg-light-surface-container-low border border-light-outline-variant flex items-start sm:items-center gap-gutter-sm">
      <Info className="w-4 h-4 text-light-tertiary shrink-0 mt-0.5 sm:mt-0" aria-hidden="true" />
      <p className="font-body text-body-sm text-light-on-surface-variant">{message}</p>
    </div>
  );
};
