import React from 'react';
import { AlertCircle, CheckCircle2, FolderArchive, Settings2 } from 'lucide-react';
import type { ActivityFeedItem } from '../../types/compliance';

interface RecentActivityCardProps {
  items: ActivityFeedItem[];
}

export const RecentActivityCard: React.FC<RecentActivityCardProps> = ({ items }) => {
  const renderIcon = (type: ActivityFeedItem['type']) => {
    switch (type) {
      case 'scan_completed':
        return <CheckCircle2 className="w-4 h-4 text-light-secondary shrink-0 mt-0.5" aria-hidden="true" />;
      case 'finding_flagged':
        return <AlertCircle className="w-4 h-4 text-light-error shrink-0 mt-0.5" aria-hidden="true" />;
      case 'evidence_saved':
        return <FolderArchive className="w-4 h-4 text-light-tertiary shrink-0 mt-0.5" aria-hidden="true" />;
      case 'config_updated':
        return <Settings2 className="w-4 h-4 text-light-secondary shrink-0 mt-0.5" aria-hidden="true" />;
    }
  };

  return (
    <article className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-gutter-lg flex flex-col gap-gutter-md">
      {items.slice(0, 5).map((item, idx) => (
        <div
          key={item.id}
          className={`flex items-start gap-gutter-sm ${
            idx > 0 ? 'border-t border-border-subtle pt-gutter-md' : ''
          }`}
        >
          {renderIcon(item.type)}
          <div className="flex flex-col gap-gutter-xs min-w-0">
            <div className="font-body text-body-md text-light-on-surface">{item.message}</div>
            <div className="font-mono text-mono-sm text-light-on-surface-variant tabular-nums">
              {item.meta}
            </div>
          </div>
        </div>
      ))}
    </article>
  );
};
