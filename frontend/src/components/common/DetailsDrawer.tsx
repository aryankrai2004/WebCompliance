import React, { useEffect } from 'react';
import { X } from 'lucide-react';

interface DetailsDrawerProps {
  open: boolean;
  title: string;
  subtitle?: string;
  headerBadge?: React.ReactNode;
  onClose: () => void;
  children: React.ReactNode;
  footer?: React.ReactNode;
}

export const DetailsDrawer: React.FC<DetailsDrawerProps> = ({
  open,
  title,
  subtitle,
  headerBadge,
  onClose,
  children,
  footer,
}) => {
  useEffect(() => {
    if (!open) return;
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose();
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [open, onClose]);

  if (!open) return null;

  return (
    <div
      className="fixed inset-0 z-50 flex justify-end bg-light-on-surface/35"
      role="dialog"
      aria-modal="true"
      aria-labelledby="drawer-title"
    >
      <div className="w-full max-w-2xl bg-light-surface-container-lowest border-l border-light-outline-variant h-full flex flex-col">
        <header className="px-gutter-lg py-gutter-md border-b border-light-outline-variant flex items-start justify-between gap-gutter-md bg-light-surface-container-low">
          <div className="flex flex-col gap-gutter-xs min-w-0">
            <div className="flex flex-wrap items-center gap-gutter-sm">
              {headerBadge}
              {subtitle ? (
                <span className="font-mono text-mono-sm text-light-on-surface-variant">
                  {subtitle}
                </span>
              ) : null}
            </div>
            <h2
              id="drawer-title"
              className="font-headline text-headline-md text-light-on-surface"
            >
              {title}
            </h2>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close details panel"
            className="p-2 rounded border border-light-outline-variant bg-light-surface-container-lowest text-light-on-surface-variant hover:bg-light-surface-container hover:text-light-on-surface transition-colors duration-state-change shrink-0"
          >
            <X className="w-4 h-4" aria-hidden="true" />
          </button>
        </header>

        <div className="flex-1 overflow-y-auto p-gutter-lg flex flex-col gap-gutter-lg">
          {children}
        </div>

        {footer ? (
          <footer className="px-gutter-lg py-gutter-md border-t border-light-outline-variant bg-light-surface-container-low flex flex-wrap items-center justify-end gap-gutter-sm">
            {footer}
          </footer>
        ) : null}
      </div>
    </div>
  );
};
