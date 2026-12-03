import React from 'react';
import { CheckCircle2, AlertTriangle, XCircle, Info, Circle } from 'lucide-react';

export type BadgeTone = 'success' | 'warning' | 'error' | 'info' | 'neutral' | 'burgundy';

interface BadgeProps {
  tone?: BadgeTone;
  withIcon?: boolean;
  children: React.ReactNode;
  className?: string;
}

const TONE_CLASSES: Record<BadgeTone, string> = {
  success: 'bg-semantic-success-bg text-semantic-success border-semantic-success-border',
  warning: 'bg-semantic-warning-bg text-semantic-warning border-semantic-warning-border',
  error: 'bg-semantic-error-bg text-semantic-error border-semantic-error-border',
  info: 'bg-semantic-info-bg text-semantic-info border-semantic-info-border',
  neutral: 'bg-canvas-muted text-ink-600 border-warm-200',
  burgundy: 'bg-burgundy-50 text-burgundy-700 border-burgundy-200',
};

const TONE_ICONS: Record<BadgeTone, React.ComponentType<{ className?: string }>> = {
  success: CheckCircle2,
  warning: AlertTriangle,
  error: XCircle,
  info: Info,
  neutral: Circle,
  burgundy: Circle,
};

export const Badge: React.FC<BadgeProps> = ({
  tone = 'neutral',
  withIcon = true,
  children,
  className = '',
}) => {
  const Icon = TONE_ICONS[tone];
  return (
    <span
      className={`inline-flex items-center gap-1 px-2 py-0.5 rounded text-[11px] font-medium border ${TONE_CLASSES[tone]} ${className}`}
    >
      {withIcon && <Icon className="w-3 h-3 shrink-0" aria-hidden="true" />}
      <span>{children}</span>
    </span>
  );
};
