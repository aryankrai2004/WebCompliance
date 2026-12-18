import React from 'react';
import { ChevronRight } from 'lucide-react';
import { Link } from 'react-router-dom';
import { ROUTES } from '../../constants/routes';

interface BreadcrumbsProps {
  currentLabel: string;
}

export const Breadcrumbs: React.FC<BreadcrumbsProps> = ({ currentLabel }) => {
  return (
    <nav aria-label="Breadcrumb" className="flex items-center gap-gutter-xs min-w-0">
      <Link
        to={ROUTES.DASHBOARD}
        className="font-body text-body-sm text-light-on-surface-variant hover:text-light-on-surface hidden sm:inline whitespace-nowrap"
      >
        WebCompliance Scanner
      </Link>
      <ChevronRight
        className="w-3.5 h-3.5 text-light-on-surface-variant hidden sm:inline shrink-0"
        aria-hidden="true"
      />
      <span className="font-headline text-headline-sm text-light-on-surface truncate">
        {currentLabel}
      </span>
    </nav>
  );
};
