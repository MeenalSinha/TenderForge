/* eslint-disable @typescript-eslint/no-explicit-any */
import React from 'react';
import {
  ArrowRight,
  Calendar,
  CheckCircle2,
  Compass,
  FileSearch,
  Layers,
  ShieldCheck,
} from 'lucide-react';
import { Tender, User } from '../../types';
import { Badge, Button, EmptyState, SectionHeader } from '../ui';

interface DashboardViewProps {
  user: User;
  tenders: Tender[];
  opportunities: any[];
  recommendations: any[];
  switchStatus: any;
  marketTrends: any;
  bidLearning: any;
  onSelectTender: (id: string) => void;
  onNavigateTab: (tabId: string) => void;
}

export const DashboardView: React.FC<DashboardViewProps> = ({
  user,
  tenders,
  opportunities,
  recommendations,
  switchStatus,
  onSelectTender,
  onNavigateTab,
}) => {
  const activeTenders = tenders.filter(
    (t) => !['won', 'lost', 'cancelled', 'withdrawn', 'abandoned'].includes((t.status || '').toLowerCase())
  );

  const totalPipelineValue = activeTenders.reduce(
    (sum, t) => sum + (t.estimated_value || 0),
    0
  );

  const upcomingDeadlines = [...activeTenders]
    .filter((t) => Boolean(t.submission_deadline))
    .sort((a, b) =>
      String(a.submission_deadline).localeCompare(String(b.submission_deadline))
    )
    .slice(0, 5);

  const isBrokerActive = Boolean(
    switchStatus?.internal_broker_active || switchStatus?.status === 'connected'
  );

  const statusTone = (status?: string) => {
    const s = (status || '').toLowerCase();
    if (s === 'approved' || s === 'won' || s === 'submitted') return 'success';
    if (s === 'in_review' || s === 'review' || s === 'analyzing') return 'warning';
    if (s === 'rejected' || s === 'lost' || s === 'cancelled') return 'error';
    return 'neutral';
  };

  return (
    <div className="space-y-6">
      <SectionHeader
        title="Operational Overview"
        subtitle={`Signed in as ${user.full_name || user.email} (${user.role})`}
        actions={
          <>
            <Button variant="secondary" onClick={() => onNavigateTab('opportunities')}>
              <Compass className="w-3.5 h-3.5" aria-hidden="true" />
              Opportunities
            </Button>
            <Button variant="primary" onClick={() => onNavigateTab('intelligence')}>
              <FileSearch className="w-3.5 h-3.5" aria-hidden="true" />
              Analyze Tender
            </Button>
          </>
        }
      />

      {/* Compact Metric Strip (not identical bloated KPI cards) */}
      <div className="bg-surface border border-warm-200 rounded-lg divide-y sm:divide-y-0 sm:divide-x divide-warm-200 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4">
        <div className="px-5 py-3.5">
          <div className="text-[11px] font-medium uppercase tracking-wider text-ink-500">
            Active Tenders
          </div>
          <div className="mt-1 flex items-baseline justify-between">
            <span className="text-xl font-semibold text-ink-900 font-mono tabular-nums">
              {activeTenders.length}
            </span>
            <span className="text-[11px] text-ink-500">{tenders.length} total</span>
          </div>
        </div>

        <div className="px-5 py-3.5">
          <div className="text-[11px] font-medium uppercase tracking-wider text-ink-500">
            Active Pipeline Value
          </div>
          <div className="mt-1 flex items-baseline justify-between">
            <span className="text-xl font-semibold text-ink-900 font-mono tabular-nums">
              {totalPipelineValue > 0 ? `$${totalPipelineValue.toLocaleString()}` : '—'}
            </span>
            <span className="text-[11px] text-ink-500">Est.</span>
          </div>
        </div>

        <div className="px-5 py-3.5">
          <div className="text-[11px] font-medium uppercase tracking-wider text-ink-500">
            Tracked Opportunities
          </div>
          <div className="mt-1 flex items-baseline justify-between">
            <span className="text-xl font-semibold text-ink-900 font-mono tabular-nums">
              {opportunities.length}
            </span>
            <button
              type="button"
              onClick={() => onNavigateTab('opportunities')}
              className="text-[11px] font-medium text-burgundy-700 hover:underline"
            >
              Review
            </button>
          </div>
        </div>

        <div className="px-5 py-3.5">
          <div className="text-[11px] font-medium uppercase tracking-wider text-ink-500">
            Agent Subsystem
          </div>
          <div className="mt-1 flex items-center justify-between">
            <Badge tone={isBrokerActive ? 'success' : 'warning'}>
              {isBrokerActive ? 'Broker Active' : 'Standby'}
            </Badge>
            <span className="text-[11px] font-mono text-ink-500">
              {switchStatus?.agents_registered ?? 5} agents
            </span>
          </div>
        </div>
      </div>

      {/* Main Two-Column Operational Layout */}
      <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
        {/* Left 2 Columns: Active Tenders Table */}
        <div className="xl:col-span-2 space-y-3">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-semibold text-ink-900 flex items-center gap-2">
              <Layers className="w-4 h-4 text-burgundy-700" aria-hidden="true" />
              Active Tenders &amp; Pursuits
            </h3>
            <button
              type="button"
              onClick={() => onNavigateTab('portfolio')}
              className="text-xs font-medium text-burgundy-700 hover:underline inline-flex items-center gap-1"
            >
              All Tenders
              <ArrowRight className="w-3.5 h-3.5" aria-hidden="true" />
            </button>
          </div>

          {tenders.length === 0 ? (
            <EmptyState
              title="No tenders in this workspace yet"
              description="Ingest a procurement document or import opportunities to begin bid analysis and proposal preparation."
              action={
                <Button variant="primary" onClick={() => onNavigateTab('intelligence')}>
                  Upload Tender Document
                </Button>
              }
            />
          ) : (
            <div className="bg-surface border border-warm-200 rounded-lg overflow-hidden">
              <div className="overflow-x-auto">
                <table className="w-full text-left border-collapse text-xs">
                  <thead>
                    <tr className="bg-canvas-muted border-b border-warm-200 text-[11px] font-semibold uppercase tracking-wider text-ink-600">
                      <th className="py-2.5 px-4">Tender</th>
                      <th className="py-2.5 px-3">Authority</th>
                      <th className="py-2.5 px-3">Status</th>
                      <th className="py-2.5 px-3 text-right">Est. Value</th>
                      <th className="py-2.5 px-3">Deadline</th>
                      <th className="py-2.5 px-4 text-right">Action</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-warm-200">
                    {tenders.slice(0, 8).map((t) => (
                      <tr key={t.id} className="hover:bg-surface-hover transition-colors">
                        <td className="py-3 px-4">
                          <div className="font-medium text-ink-900">{t.title}</div>
                          {t.reference_number && (
                            <div className="text-[11px] font-mono text-ink-500">
                              {t.reference_number}
                            </div>
                          )}
                        </td>
                        <td className="py-3 px-3 text-ink-700">
                          {t.issuing_authority || '—'}
                        </td>
                        <td className="py-3 px-3">
                          <Badge tone={statusTone(t.status)}>
                            {(t.status || 'draft').replace(/_/g, ' ')}
                          </Badge>
                        </td>
                        <td className="py-3 px-3 text-right font-mono tabular-nums text-ink-800">
                          {t.estimated_value != null
                            ? `${t.estimated_value.toLocaleString()} ${t.currency || 'USD'}`
                            : '—'}
                        </td>
                        <td className="py-3 px-3 font-mono text-ink-600">
                          {t.submission_deadline
                            ? String(t.submission_deadline).slice(0, 10)
                            : '—'}
                        </td>
                        <td className="py-3 px-4 text-right">
                          <button
                            type="button"
                            onClick={() => {
                              onSelectTender(t.id);
                              onNavigateTab('intelligence');
                            }}
                            className="text-xs font-medium text-burgundy-700 hover:underline"
                          >
                            Open
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </div>

        {/* Right Column: Deadlines & Bid Recommendations */}
        <div className="space-y-5">
          <div className="bg-surface border border-warm-200 rounded-lg p-4 space-y-3">
            <div className="flex items-center justify-between border-b border-warm-200 pb-2.5">
              <h3 className="text-xs font-semibold uppercase tracking-wider text-ink-700 flex items-center gap-1.5">
                <Calendar className="w-3.5 h-3.5 text-burgundy-700" aria-hidden="true" />
                Upcoming Deadlines
              </h3>
              <button
                type="button"
                onClick={() => onNavigateTab('deadlines')}
                className="text-[11px] font-medium text-burgundy-700 hover:underline"
              >
                Schedule
              </button>
            </div>
            {upcomingDeadlines.length === 0 ? (
              <p className="text-xs text-ink-500 py-2">No submission deadlines recorded.</p>
            ) : (
              <ul className="divide-y divide-warm-200">
                {upcomingDeadlines.map((t) => (
                  <li key={t.id} className="py-2 flex items-center justify-between gap-2 text-xs">
                    <button
                      type="button"
                      onClick={() => {
                        onSelectTender(t.id);
                        onNavigateTab('deadlines');
                      }}
                      className="text-left font-medium text-ink-800 hover:text-burgundy-700 truncate"
                    >
                      {t.title}
                    </button>
                    <span className="font-mono text-[11px] text-ink-500 shrink-0">
                      {String(t.submission_deadline).slice(0, 10)}
                    </span>
                  </li>
                ))}
              </ul>
            )}
          </div>

          <div className="bg-surface border border-warm-200 rounded-lg p-4 space-y-3">
            <div className="flex items-center justify-between border-b border-warm-200 pb-2.5">
              <h3 className="text-xs font-semibold uppercase tracking-wider text-ink-700 flex items-center gap-1.5">
                <ShieldCheck className="w-3.5 h-3.5 text-burgundy-700" aria-hidden="true" />
                Bid Recommendations
              </h3>
              <button
                type="button"
                onClick={() => onNavigateTab('bid_decision')}
                className="text-[11px] font-medium text-burgundy-700 hover:underline"
              >
                Evaluate
              </button>
            </div>
            {recommendations.length === 0 ? (
              <p className="text-xs text-ink-500 py-2">
                No opportunity evaluations recorded yet. Run Bid/No-Bid analysis on an opportunity to view gated recommendations.
              </p>
            ) : (
              <ul className="divide-y divide-warm-200">
                {recommendations.slice(0, 4).map((rec: any, idx: number) => (
                  <li key={rec.id || idx} className="py-2 space-y-1 text-xs">
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-medium text-ink-900 truncate">
                        {rec.opportunity_title || rec.title || 'Opportunity'}
                      </span>
                      <Badge tone="burgundy" withIcon={false}>
                        {rec.overall_match_score ?? rec.score ?? '—'}%
                      </Badge>
                    </div>
                    <div className="text-[11px] text-ink-500 flex items-center gap-1.5">
                      <CheckCircle2 className="w-3 h-3 text-semantic-success shrink-0" aria-hidden="true" />
                      <span className="truncate">{rec.buyer_name || rec.recommendation || 'Evaluated'}</span>
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </div>

          <div className="bg-surface border border-warm-200 rounded-lg p-4 space-y-2">
            <h3 className="text-xs font-semibold uppercase tracking-wider text-ink-700">
              Quick Governance Links
            </h3>
            <div className="grid grid-cols-2 gap-2 text-xs">
              <button
                type="button"
                onClick={() => onNavigateTab('bid_readiness')}
                className="px-2.5 py-1.5 text-left rounded border border-warm-200 bg-canvas hover:bg-canvas-subtle text-ink-800 font-medium"
              >
                Bid Readiness
              </button>
              <button
                type="button"
                onClick={() => onNavigateTab('human_approval')}
                className="px-2.5 py-1.5 text-left rounded border border-warm-200 bg-canvas hover:bg-canvas-subtle text-ink-800 font-medium"
              >
                Human Approvals
              </button>
              <button
                type="button"
                onClick={() => onNavigateTab('amendments')}
                className="px-2.5 py-1.5 text-left rounded border border-warm-200 bg-canvas hover:bg-canvas-subtle text-ink-800 font-medium"
              >
                Amendments
              </button>
              <button
                type="button"
                onClick={() => onNavigateTab('operational_readiness')}
                className="px-2.5 py-1.5 text-left rounded border border-warm-200 bg-canvas hover:bg-canvas-subtle text-ink-800 font-medium"
              >
                Preflight &amp; Ops
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
