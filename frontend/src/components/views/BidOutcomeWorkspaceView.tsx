/* eslint-disable @typescript-eslint/no-explicit-any */
import React, { useCallback, useEffect, useState } from 'react';
import { BarChart3, CheckCircle2, Info } from 'lucide-react';
import { apiRequest } from '../../api/client';

interface BidOutcomeWorkspaceViewProps {
  organizationId: string;
}

export const BidOutcomeWorkspaceView: React.FC<BidOutcomeWorkspaceViewProps> = ({
  organizationId,
}) => {
  const [learning, setLearning] = useState<any>(null);
  const [recommendations, setRecommendations] = useState<any[]>([]);
  const [error, setError] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    if (!organizationId) return;
    setError(null);
    const [lRes, rRes] = await Promise.all([
      apiRequest(`/analytics/bid-learning?organization_id=${organizationId}`),
      apiRequest(`/analytics/learning-recommendations?organization_id=${organizationId}`),
    ]);
    if (lRes.success && lRes.data) {
      setLearning(lRes.data);
    } else if (!lRes.success) {
      setError(lRes.message || 'Failed to load bid outcome analytics.');
    }
    if (rRes.success && (rRes.data as any)?.recommendations) {
      setRecommendations((rRes.data as any).recommendations);
    }
  }, [organizationId]);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  return (
    <div className="space-y-6">
      <div className="border-b border-navy-700/60 pb-4">
        <h2 className="text-xl font-bold text-white flex items-center gap-2">
          <BarChart3 className="w-5 h-5 text-cyan-400" />
          Bid Outcomes &amp; Closed-Loop Learning
        </h2>
        <p className="text-xs text-slate-400 mt-1">
          Persisted win/loss analytics, structured debriefs, and human-reviewed learning recommendations.
        </p>
      </div>

      {error && (
        <div className="p-3 bg-rose-500/10 border border-rose-500/30 rounded-xl text-xs text-rose-300">
          {error}
        </div>
      )}

      {!learning ? (
        <div className="p-6 bg-navy-850 border border-navy-700/60 rounded-2xl text-xs text-slate-400">
          Loading outcome analytics...
        </div>
      ) : (
        <div className="space-y-4">
          <div className="p-4 bg-navy-900 border border-navy-700/60 rounded-xl flex items-start gap-2 text-xs text-slate-300">
            <Info className="w-4 h-4 text-cyan-400 shrink-0 mt-0.5" />
            <span>{learning.projection_notice}</span>
          </div>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-xs">
            <div className="p-4 bg-navy-850 border border-navy-700/60 rounded-xl">
              <div className="text-slate-400">Recorded Outcomes</div>
              <div className="text-lg font-bold text-white mt-1">{learning.total_recorded_outcomes}</div>
            </div>
            <div className="p-4 bg-navy-850 border border-navy-700/60 rounded-xl">
              <div className="text-slate-400">Win Rate (Won / Decided)</div>
              <div className="text-lg font-bold text-emerald-400 mt-1">{learning.win_rate_percentage}%</div>
            </div>
            <div className="p-4 bg-navy-850 border border-navy-700/60 rounded-xl">
              <div className="text-slate-400">Won / Lost / Cancelled</div>
              <div className="text-lg font-bold text-white mt-1">
                {learning.counts?.won || 0} / {learning.counts?.lost || 0} / {learning.counts?.cancelled || 0}
              </div>
            </div>
            <div className="p-4 bg-navy-850 border border-navy-700/60 rounded-xl">
              <div className="text-slate-400">Total Won Value</div>
              <div className="text-lg font-bold text-white mt-1">{learning.total_won_contract_value}</div>
            </div>
          </div>
        </div>
      )}

      <div className="space-y-3">
        <h3 className="text-sm font-bold text-white">Learning Recommendations (Human Review Required)</h3>
        {recommendations.length === 0 ? (
          <p className="text-xs text-slate-400">No learning recommendations generated yet.</p>
        ) : (
          <div className="space-y-2">
            {recommendations.map((rec: any) => (
              <div key={rec.id} className="p-4 bg-navy-850 border border-navy-700/60 rounded-xl text-xs space-y-1">
                <div className="flex items-center justify-between">
                  <span className="font-bold text-white flex items-center gap-1.5">
                    <CheckCircle2 className="w-3.5 h-3.5 text-cyan-400" />
                    {rec.pattern_category}
                  </span>
                  <span className="font-mono text-amber-400">{rec.status}</span>
                </div>
                <p className="text-slate-300">{rec.recommendation_text}</p>
                <p className="text-[11px] text-slate-400">{rec.reliability_notice}</p>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};
