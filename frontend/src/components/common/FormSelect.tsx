import React from 'react';

interface FormSelectOption {
  value: string;
  label: string;
}

interface FormSelectProps extends React.SelectHTMLAttributes<HTMLSelectElement> {
  label: string;
  options: FormSelectOption[];
  helperText?: string;
}

export const FormSelect: React.FC<FormSelectProps> = ({
  label,
  options,
  helperText,
  className = '',
  ...props
}) => {
  return (
    <label className="flex flex-col gap-gutter-xs w-full">
      <span className="font-body text-label-md text-light-on-surface">{label}</span>
      <select
        {...props}
        className={`w-full px-gutter-md py-gutter-sm bg-light-surface-container-lowest border border-light-outline-variant rounded font-body text-body-md text-light-on-surface focus:border-light-secondary focus:ring-1 focus:ring-light-secondary ${className}`}
      >
        {options.map((opt) => (
          <option key={opt.value} value={opt.value}>
            {opt.label}
          </option>
        ))}
      </select>
      {helperText ? (
        <span className="font-body text-body-sm text-light-on-surface-variant">{helperText}</span>
      ) : null}
    </label>
  );
};
