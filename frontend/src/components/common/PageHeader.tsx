import React from 'react';

interface PageHeaderProps {
  title: string;
  subtitle: string;
  actions?: React.ReactNode;
  badge?: React.ReactNode;
}

export const PageHeader: React.FC<PageHeaderProps> = ({
  title,
  subtitle,
  actions,
  badge,
}) => {
  return (
    <section className="flex flex-col sm:flex-row sm:items-center justify-between gap-gutter-md">
      <div className="flex flex-col gap-gutter-xs min-w-0">
        <div className="flex flex-wrap items-center gap-gutter-sm">
          <h1 className="font-headline text-headline-lg text-light-on-surface text-balance">
            {title}
          </h1>
          {badge}
        </div>
        <p className="font-body text-body-lg text-light-on-surface-variant text-pretty">
          {subtitle}
        </p>
      </div>
      {actions ? (
        <div className="flex flex-wrap items-center gap-gutter-sm shrink-0">{actions}</div>
      ) : null}
    </section>
  );
};
