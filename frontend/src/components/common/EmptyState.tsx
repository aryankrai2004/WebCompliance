import React from 'react';
import { Inbox } from 'lucide-react';

interface EmptyStateProps {
  title: string;
  description: string;
  action?: React.ReactNode;
  icon?: React.ReactNode;
}

export const EmptyState: React.FC<EmptyStateProps> = ({
  title,
  description,
  action,
  icon,
}) => {
  return (
    <div className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-gutter-xl flex flex-col items-center justify-center text-center gap-gutter-sm">
      <div className="w-11 h-11 rounded-full bg-light-surface-container flex items-center justify-center text-light-on-surface-variant">
        {icon ?? <Inbox className="w-5 h-5" aria-hidden="true" />}
      </div>
      <h3 className="font-headline text-headline-sm text-light-on-surface">{title}</h3>
      <p className="font-body text-body-md text-light-on-surface-variant max-w-md">
        {description}
      </p>
      {action ? <div className="pt-gutter-xs">{action}</div> : null}
    </div>
  );
};
