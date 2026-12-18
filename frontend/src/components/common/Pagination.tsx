import React from 'react';
import { ChevronLeft, ChevronRight } from 'lucide-react';

interface PaginationProps {
  currentPage: number;
  totalPages: number;
  totalItems: number;
  pageSize: number;
  onPageChange: (page: number) => void;
}

export const Pagination: React.FC<PaginationProps> = ({
  currentPage,
  totalPages,
  totalItems,
  pageSize,
  onPageChange,
}) => {
  if (totalItems === 0) return null;

  const start = (currentPage - 1) * pageSize + 1;
  const end = Math.min(totalItems, currentPage * pageSize);

  return (
    <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-gutter-sm px-gutter-md py-gutter-sm border-t border-light-outline-variant bg-light-surface-container-low rounded-b-md">
      <div className="font-body text-body-sm text-light-on-surface-variant tabular-nums">
        Showing <span className="font-bold text-light-on-surface">{start}</span>–
        <span className="font-bold text-light-on-surface">{end}</span> of{' '}
        <span className="font-bold text-light-on-surface">{totalItems}</span> records
      </div>
      <div className="flex items-center gap-gutter-xs">
        <button
          type="button"
          onClick={() => onPageChange(currentPage - 1)}
          disabled={currentPage <= 1}
          aria-label="Previous page"
          className="inline-flex items-center gap-1 px-gutter-sm py-1.5 rounded border border-light-outline-variant bg-light-surface-container-lowest font-body text-label-md text-light-on-surface disabled:opacity-40 disabled:cursor-not-allowed hover:bg-light-surface-container transition-colors duration-state-change"
        >
          <ChevronLeft className="w-4 h-4" aria-hidden="true" />
          <span>Previous</span>
        </button>
        <span className="px-gutter-sm font-mono text-mono-sm text-light-on-surface-variant tabular-nums">
          Page {currentPage} / {Math.max(1, totalPages)}
        </span>
        <button
          type="button"
          onClick={() => onPageChange(currentPage + 1)}
          disabled={currentPage >= totalPages}
          aria-label="Next page"
          className="inline-flex items-center gap-1 px-gutter-sm py-1.5 rounded border border-light-outline-variant bg-light-surface-container-lowest font-body text-label-md text-light-on-surface disabled:opacity-40 disabled:cursor-not-allowed hover:bg-light-surface-container transition-colors duration-state-change"
        >
          <span>Next</span>
          <ChevronRight className="w-4 h-4" aria-hidden="true" />
        </button>
      </div>
    </div>
  );
};
