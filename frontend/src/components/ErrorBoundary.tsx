import React from 'react';
import { AlertTriangle, RotateCcw } from 'lucide-react';

interface ErrorBoundaryState {
  hasError: boolean;
  message: string;
}

export class ErrorBoundary extends React.Component<
  { children: React.ReactNode },
  ErrorBoundaryState
> {
  constructor(props: { children: React.ReactNode }) {
    super(props);
    this.state = { hasError: false, message: '' };
  }

  static getDerivedStateFromError(error: Error): ErrorBoundaryState {
    return { hasError: true, message: error?.message || 'Unexpected rendering error' };
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="min-h-screen bg-canvas text-ink-900 flex items-center justify-center p-6">
          <div className="max-w-md w-full bg-surface border border-warm-200 rounded-lg p-6 shadow-card-subtle space-y-4">
            <div className="flex items-center gap-2.5 text-semantic-error font-semibold">
              <AlertTriangle className="w-5 h-5" aria-hidden="true" />
              <span>Application View Error</span>
            </div>
            <p className="text-xs text-ink-600 font-mono bg-canvas-muted p-3 rounded border border-warm-200">
              {this.state.message}
            </p>
            <button
              type="button"
              onClick={() => window.location.reload()}
              className="px-4 py-2 bg-burgundy-700 hover:bg-burgundy-800 text-white rounded-md text-xs font-semibold inline-flex items-center gap-1.5"
            >
              <RotateCcw className="w-3.5 h-3.5" aria-hidden="true" />
              Reload Application
            </button>
          </div>
        </div>
      );
    }
    return this.props.children;
  }
}
