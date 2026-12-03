import React from 'react';
import { AlertTriangle, Inbox, Loader2, X } from 'lucide-react';
import { Button } from './Button';

export const SectionHeader: React.FC<{
  title: string;
  subtitle?: string;
  actions?: React.ReactNode;
}> = ({ title, subtitle, actions }) => (
  <div className="flex flex-wrap items-start justify-between gap-4 border-b border-warm-200 pb-4">
    <div>
      <h2 className="text-lg font-semibold text-ink-900 tracking-tight">{title}</h2>
      {subtitle && <p className="text-xs text-ink-600 mt-1">{subtitle}</p>}
    </div>
    {actions && <div className="flex flex-wrap items-center gap-2">{actions}</div>}
  </div>
);

export const EmptyState: React.FC<{
  title: string;
  description?: string;
  action?: React.ReactNode;
}> = ({ title, description, action }) => (
  <div className="bg-surface border border-warm-200 rounded-lg p-8 text-center">
    <Inbox className="w-6 h-6 text-ink-400 mx-auto mb-2" aria-hidden="true" />
    <div className="text-sm font-medium text-ink-900">{title}</div>
    {description && <p className="text-xs text-ink-600 mt-1 max-w-md mx-auto">{description}</p>}
    {action && <div className="mt-4">{action}</div>}
  </div>
);

export const LoadingState: React.FC<{ label?: string }> = ({ label = 'Loading...' }) => (
  <div className="bg-surface border border-warm-200 rounded-lg p-6 flex items-center gap-2.5 text-xs text-ink-600">
    <Loader2 className="w-4 h-4 animate-spin text-burgundy-700 shrink-0" aria-hidden="true" />
    <span>{label}</span>
  </div>
);

export const ErrorState: React.FC<{
  message: string;
  onRetry?: () => void;
}> = ({ message, onRetry }) => (
  <div
    role="alert"
    className="p-3 bg-semantic-error-bg border border-semantic-error-border rounded-md text-xs text-semantic-error flex items-center justify-between gap-3"
  >
    <div className="flex items-center gap-2">
      <AlertTriangle className="w-4 h-4 shrink-0" aria-hidden="true" />
      <span>{message}</span>
    </div>
    {onRetry && (
      <Button variant="secondary" size="sm" onClick={onRetry}>
        Retry
      </Button>
    )}
  </div>
);

export const Modal: React.FC<{
  open: boolean;
  title: string;
  onClose: () => void;
  children: React.ReactNode;
}> = ({ open, title, onClose, children }) => {
  if (!open) return null;
  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-ink-900/40 p-4"
      role="dialog"
      aria-modal="true"
      aria-label={title}
    >
      <div className="bg-surface border border-warm-200 rounded-lg shadow-dropdown w-full max-w-lg max-h-[90vh] overflow-y-auto">
        <div className="flex items-center justify-between px-5 py-3.5 border-b border-warm-200">
          <h3 className="text-sm font-semibold text-ink-900">{title}</h3>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close dialog"
            className="p-1 rounded text-ink-500 hover:text-ink-900 hover:bg-canvas-subtle"
          >
            <X className="w-4 h-4" />
          </button>
        </div>
        <div className="p-5">{children}</div>
      </div>
    </div>
  );
};
