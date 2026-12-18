import React from 'react';
import { Loader2 } from 'lucide-react';

interface LoadingStateProps {
  message?: string;
}

export const LoadingState: React.FC<LoadingStateProps> = ({
  message = 'Loading local assessment workspace...',
}) => {
  return (
    <div
      role="status"
      aria-live="polite"
      className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-gutter-xl flex flex-col items-center justify-center gap-gutter-sm text-center"
    >
      <Loader2 className="w-6 h-6 text-light-secondary animate-spin" aria-hidden="true" />
      <p className="font-body text-body-md text-light-on-surface-variant">{message}</p>
    </div>
  );
};
