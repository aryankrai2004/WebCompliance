import React from 'react';

interface ChartCardProps {
  title: string;
  subtitle?: string;
  headerRight?: React.ReactNode;
  children: React.ReactNode;
}

export const ChartCard: React.FC<ChartCardProps> = ({
  title,
  subtitle,
  headerRight,
  children,
}) => {
  return (
    <article className="h-full bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-gutter-lg flex flex-col justify-between gap-gutter-md">
      <header className="flex items-start justify-between gap-gutter-sm">
        <div>
          <h2 className="font-headline text-headline-sm text-light-on-surface">{title}</h2>
          {subtitle ? (
            <p className="font-body text-body-sm text-light-on-surface-variant">{subtitle}</p>
          ) : null}
        </div>
        {headerRight}
      </header>
      <div className="w-full">{children}</div>
    </article>
  );
};
