import React from 'react';

interface ProgressBarProps {
  value: number;
  label?: string;
  barClassName?: string;
  showPercent?: boolean;
}

export const ProgressBar: React.FC<ProgressBarProps> = ({
  value,
  label,
  barClassName = 'bg-light-secondary',
  showPercent = false,
}) => {
  const clamped = Math.max(0, Math.min(100, value));
  return (
    <div className="w-full flex flex-col gap-gutter-xs">
      {(label || showPercent) && (
        <div className="flex items-center justify-between gap-gutter-sm">
          {label ? (
            <span className="font-body text-label-md text-light-on-surface">{label}</span>
          ) : (
            <span />
          )}
          {showPercent && (
            <span className="font-mono text-mono-sm text-light-on-surface tabular-nums font-bold">
              {clamped}%
            </span>
          )}
        </div>
      )}
      <div
        role="progressbar"
        aria-valuenow={clamped}
        aria-valuemin={0}
        aria-valuemax={100}
        aria-label={label ?? 'Progress'}
        className="w-full h-2.5 rounded-full bg-light-surface-container overflow-hidden"
      >
        <div
          className={`h-full rounded-full transition-all duration-surface-enter ${barClassName}`}
          style={{ width: `${clamped}%` }}
        />
      </div>
    </div>
  );
};
