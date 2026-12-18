import React from 'react';

interface FormInputProps extends React.InputHTMLAttributes<HTMLInputElement> {
  label: string;
  helperText?: string;
  error?: string;
  icon?: React.ReactNode;
  mono?: boolean;
}

export const FormInput: React.FC<FormInputProps> = ({
  label,
  helperText,
  error,
  icon,
  mono = false,
  className = '',
  ...props
}) => {
  return (
    <label className="flex flex-col gap-gutter-xs w-full">
      <span className="font-body text-label-md text-light-on-surface">{label}</span>
      <div className="relative flex items-center">
        {icon ? (
          <span
            className="absolute left-3 text-light-on-surface-variant pointer-events-none"
            aria-hidden="true"
          >
            {icon}
          </span>
        ) : null}
        <input
          {...props}
          className={`w-full py-gutter-sm bg-light-surface-container-lowest border rounded text-light-on-surface placeholder:text-light-on-surface-variant focus:ring-1 ${
            icon ? 'pl-10 pr-gutter-md' : 'px-gutter-md'
          } ${mono ? 'font-mono text-mono-md' : 'font-body text-body-md'} ${
            error
              ? 'border-light-error focus:border-light-error focus:ring-light-error'
              : 'border-light-outline-variant focus:border-light-secondary focus:ring-light-secondary'
          } ${className}`}
        />
      </div>
      {error ? (
        <span className="font-body text-body-sm text-light-error">{error}</span>
      ) : helperText ? (
        <span className="font-body text-body-sm text-light-on-surface-variant">{helperText}</span>
      ) : null}
    </label>
  );
};
