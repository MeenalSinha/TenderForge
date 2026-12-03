/* eslint-disable @typescript-eslint/no-explicit-any */
import React, { useCallback, useEffect, useState } from 'react';
import { Briefcase, AlertTriangle, TrendingUp, Info } from 'lucide-react';
import { apiRequest } from '../../api/client';

interface PortfolioIntelligenceViewProps {
  organizationId: string;
}

export const PortfolioIntelligenceView: React.FC<PortfolioIntelligenceViewProps> = ({
  organizationId,
}) => {
  const [intel, setIntel] = useState<any>(null);
  const [plan, setPlan] = useState<any>(null);
  const [categoryFilter, setCategoryFilter] = useState('');
  const [buyerFilter, setBuyerFilter] = useState('');
  const [daysFilter, setDaysFilter] = useState('');
  const [error, setError] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    if (!organizationId) return;
    setError(null);
    const params = new URLSearchParams({ organization_id: organizationId });
    if (categoryFilter.trim()) params.set('category', categoryFilter.trim());
    if (buyerFilter.trim()) params.set('buyer', buyerFilter.trim());
    if (daysFilter.trim()) params.set('days', daysFilter.trim());
    const [iRes, pRes] = await Promise.all([
      apiRequest(`/portfolio/organization/intelligence?${params.toString()}`),
      apiRequest(`/portfolio/organization/strategic-plan?organization_id=${organizationId}`),
    ]);
    if (iRes.success && iRes.data) {
      setIntel(iRes.data);
    } else if (!iRes.success) {
      setError(iRes.message || 'Failed to load organization portfolio intelligence.');
    }
    if (pRes.success && pRes.data) {
      setPlan(pRes.data);
    }
  }, [organizationId, categoryFilter, buyerFilter, daysFilter]);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-navy-700/60 pb-4">
        <div>
          <h2 className="text-xl font-bold text-ink-900 flex items-center gap-2">
            <Briefcase className="w-5 h-5 text-burgundy-700" />
            Portfolio Intelligence &amp; Strategic Planning
          </h2>
          <p className="text-xs text-ink-600 mt-1">
            Organization-wide pipeline, verified vs unverified outcomes, deadline conflicts, and gate-safe prioritization.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <input
            type="text"
            placeholder="Filter by category"
            value={categoryFilter}
            onChange={(e) => setCategoryFilter(e.target.value)}
            className="px-3 py-1.5 bg-navy-900 border border-navy-700 rounded-md text-xs text-ink-900"
          />
          <input
            type="text"
            placeholder="Filter by buyer"
            value={buyerFilter}
            onChange={(e) => setBuyerFilter(e.target.value)}
            className="px-3 py-1.5 bg-navy-900 border border-navy-700 rounded-md text-xs text-ink-900"
          />
          <select
            value={daysFilter}
            onChange={(e) => setDaysFilter(e.target.value)}
            className="px-3 py-1.5 bg-navy-900 border border-navy-700 rounded-md text-xs text-ink-900"
          >
            <option value="">All Time</option>
            <option value="30">Last 30 Days</option>
            <option value="90">Last 90 Days</option>
            <option value="365">Last 365 Days</option>
          </select>
        </div>
      </div>

      {error && (
        <div className="p-3 bg-semantic-error-bg border border-semantic-error-border rounded-md text-xs text-semantic-error">
          {error}
        </div>
      )}

      {!intel ? (
        <div className="p-6 bg-navy-850 border border-navy-700/60 rounded-lg text-xs text-ink-600">
          Loading portfolio intelligence...
        </div>
      ) : (
        <div className="space-y-4">
          <div className="p-4 bg-navy-900 border border-navy-700/60 rounded-md flex items-start gap-2 text-xs text-ink-700">
            <Info className="w-4 h-4 text-burgundy-700 shrink-0 mt-0.5" />
            <span>{intel.forecasting?.disclosure}</span>
          </div>

          <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-xs">
            <div className="p-4 bg-navy-850 border border-navy-700/60 rounded-md">
              <div className="text-ink-600">Total / Active Bids</div>
              <div className="text-lg font-bold text-ink-900 mt-1">
                {intel.total_tenders} / {intel.active_bids_count}
              </div>
            </div>
            <div className="p-4 bg-navy-850 border border-navy-700/60 rounded-md">
              <div className="text-ink-600">Win Rate (Won / Decided)</div>
              <div className="text-lg font-bold text-semantic-success mt-1">
                {intel.outcomes?.win_rate_percentage}% (N={intel.outcomes?.eligible_decided})
              </div>
            </div>
            <div className="p-4 bg-navy-850 border border-navy-700/60 rounded-md">
              <div className="text-ink-600">Verified / Unverified Outcomes</div>
              <div className="text-lg font-bold text-ink-900 mt-1">
                {intel.outcomes?.verified_official} / {intel.outcomes?.unverified}
              </div>
            </div>
            <div className="p-4 bg-navy-850 border border-navy-700/60 rounded-md">
              <div className="text-ink-600">Open Tasks / Critical Amends</div>
              <div className="text-lg font-bold text-semantic-warning mt-1">
                {intel.readiness_and_exposure?.open_human_tasks} / {intel.readiness_and_exposure?.unacknowledged_critical_amendments}
              </div>
            </div>
          </div>

          {plan && (
            <div className="p-4 bg-navy-850 border border-navy-700/60 rounded-lg space-y-3 text-xs">
              <div className="font-bold text-ink-900 flex items-center gap-2">
                <TrendingUp className="w-4 h-4 text-burgundy-700" />
                Strategic Bid Plan ({plan.active_bids_count} active pursuits)
              </div>
              {plan.concentration_warnings?.map((w: string, i: number) => (
                <div key={i} className="flex items-center gap-2 text-semantic-warning">
                  <AlertTriangle className="w-3.5 h-3.5 shrink-0" />
                  <span>{w}</span>
                </div>
              ))}
              {plan.deadline_conflicts?.length > 0 && (
                <div className="text-semantic-error">
                  {plan.deadline_conflicts.length} deadline conflict(s) detected within 48 hours.
                </div>
              )}
              <div className="space-y-1.5">
                {plan.prioritized_bids?.slice(0, 10).map((b: any) => (
                  <div key={b.tender_id} className="flex items-center justify-between p-2 bg-navy-900 rounded-lg">
                    <span className="text-ink-900 font-medium">{b.title}</span>
                    <span className={`font-mono ${b.eligibility_gates_passed ? 'text-semantic-success' : 'text-semantic-error'}`}>
                      {b.eligibility_gates_passed ? `ELIGIBLE (${b.evaluation_score})` : 'GATE_FAILED'}
                    </span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
};
