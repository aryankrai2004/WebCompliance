import React from 'react';
import { AlertTriangle, RefreshCw } from 'lucide-react';

interface ErrorStateProps {
  title?: string;
  message: string;
  onRetry?: () => void;
}

export const ErrorState: React.FC<ErrorStateProps> = ({
  title = 'Unable to load workspace data',
  message,
  onRetry,
}) => {
  return (
    <div
      role="alert"
      className="bg-light-error-container/40 border border-light-error/30 rounded-md p-gutter-lg flex flex-col sm:flex-row sm:items-center justify-between gap-gutter-md"
    >
      <div className="flex items-start gap-gutter-sm">
        <AlertTriangle className="w-5 h-5 text-light-error shrink-0 mt-0.5" aria-hidden="true" />
        <div className="flex flex-col gap-gutter-xs">
          <h3 className="font-headline text-headline-sm text-light-on-surface">{title}</h3>
          <p className="font-body text-body-md text-light-on-surface-variant">{message}</p>
        </div>
      </div>
      {onRetry ? (
        <button
          type="button"
          onClick={onRetry}
          className="inline-flex items-center gap-gutter-xs px-gutter-md py-gutter-sm bg-light-surface-container-lowest border border-light-outline-variant rounded font-body text-label-md text-light-on-surface hover:bg-light-surface-container transition-colors duration-state-change shrink-0"
        >
          <RefreshCw className="w-4 h-4" aria-hidden="true" />
          <span>Retry</span>
        </button>
      ) : null}
    </div>
  );
};
