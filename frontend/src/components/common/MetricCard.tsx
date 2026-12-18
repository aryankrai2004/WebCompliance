import React from 'react';

interface MetricCardProps {
  label: string;
  value: string | number;
  helperText?: string;
  icon: React.ReactNode;
  valueClassName?: string;
}

export const MetricCard: React.FC<MetricCardProps> = ({
  label,
  value,
  helperText,
  icon,
  valueClassName = 'text-light-on-surface',
}) => {
  return (
    <article className="h-full bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-gutter-lg flex flex-col justify-between gap-gutter-sm">
      <div className="flex items-center justify-between gap-gutter-sm">
        <span className="font-body text-label-md text-light-on-surface-variant">
          {label}
        </span>
        <span className="shrink-0" aria-hidden="true">
          {icon}
        </span>
      </div>
      <div className={`font-headline text-display-md tabular-nums ${valueClassName}`}>
        {value}
      </div>
      {helperText ? (
        <div className="font-body text-body-sm text-light-on-surface-variant">
          {helperText}
        </div>
      ) : null}
    </article>
  );
};
