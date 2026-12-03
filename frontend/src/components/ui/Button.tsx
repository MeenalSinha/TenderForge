import React from 'react';

type ButtonVariant = 'primary' | 'secondary' | 'ghost' | 'danger';
type ButtonSize = 'sm' | 'md' | 'lg';

interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: ButtonVariant;
  size?: ButtonSize;
  loading?: boolean;
}

const VARIANT_CLASSES: Record<ButtonVariant, string> = {
  primary:
    'bg-burgundy-700 text-white hover:bg-burgundy-800 border border-burgundy-700 shadow-card-subtle disabled:opacity-50',
  secondary:
    'bg-surface text-ink-800 hover:bg-surface-hover border border-warm-300 shadow-card-subtle disabled:opacity-50',
  ghost:
    'bg-transparent text-ink-600 hover:text-ink-900 hover:bg-canvas-subtle border border-transparent disabled:opacity-50',
  danger:
    'bg-semantic-error text-white hover:bg-red-900 border border-semantic-error shadow-card-subtle disabled:opacity-50',
};

const SIZE_CLASSES: Record<ButtonSize, string> = {
  sm: 'px-2.5 py-1.5 text-xs rounded-md',
  md: 'px-3.5 py-2 text-xs font-semibold rounded-md',
  lg: 'px-4 py-2.5 text-sm font-semibold rounded-md',
};

export const Button: React.FC<ButtonProps> = ({
  variant = 'primary',
  size = 'md',
  loading = false,
  className = '',
  disabled,
  children,
  type = 'button',
  ...rest
}) => (
  <button
    type={type}
    disabled={disabled || loading}
    className={`inline-flex items-center justify-center gap-1.5 font-medium transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-burgundy-700 focus-visible:ring-offset-1 cursor-pointer disabled:cursor-not-allowed ${VARIANT_CLASSES[variant]} ${SIZE_CLASSES[size]} ${className}`}
    {...rest}
  >
    {loading && (
      <span
        className="w-3.5 h-3.5 border-2 border-current border-t-transparent rounded-full animate-spin"
        aria-hidden="true"
      />
    )}
    {children}
  </button>
);
