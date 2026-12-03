/* eslint-disable @typescript-eslint/no-explicit-any */
import React, { useCallback, useEffect, useState } from 'react';
import { BarChart3, CheckCircle2, Info, Sparkles, ThumbsUp, ThumbsDown } from 'lucide-react';
import { apiRequest } from '../../api/client';

interface BidOutcomeWorkspaceViewProps {
  organizationId: string;
}

export const BidOutcomeWorkspaceView: React.FC<BidOutcomeWorkspaceViewProps> = ({
  organizationId,
}) => {
  const [learning, setLearning] = useState<any>(null);
  const [recommendations, setRecommendations] = useState<any[]>([]);
  const [submissions, setSubmissions] = useState<any[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    if (!organizationId) return;
    setLoading(true);
    setError(null);
    const [lRes, rRes, sRes] = await Promise.all([
      apiRequest(`/analytics/bid-learning?organization_id=${organizationId}`),
      apiRequest(`/analytics/learning-recommendations?organization_id=${organizationId}`),
      apiRequest(`/submissions?organization_id=${organizationId}`),
    ]);
    if (lRes.success && lRes.data) {
      setLearning(lRes.data);
    } else if (!lRes.success) {
      setError(lRes.message || 'Failed to load bid outcome analytics.');
    }
    if (rRes.success && (rRes.data as any)?.recommendations) {
      setRecommendations((rRes.data as any).recommendations);
    }
    if (sRes.success && (sRes.data as any)?.submissions) {
      setSubmissions((sRes.data as any).submissions);
    }
    setLoading(false);
  }, [organizationId]);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  const handleGenerateRecommendations = async () => {
    setLoading(true);
    setError(null);
    const res = await apiRequest(`/analytics/learning-recommendations/generate?organization_id=${organizationId}`, {
      method: 'POST',
    });
    if (res.success) {
      await loadData();
    } else {
      setError(res.message || 'Failed to generate recommendations.');
    }
    setLoading(false);
  };

  const handleReviewRecommendation = async (recId: string, decision: 'approved' | 'rejected') => {
    setError(null);
    const res = await apiRequest(`/learning-recommendations/${recId}/review`, {
      method: 'POST',
      body: JSON.stringify({ decision, notes: `Human ${decision} via workspace.` }),
    });
    if (res.success) {
      await loadData();
    } else {
      setError(res.message || 'Failed to review recommendation.');
    }
  };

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
              <div className="text-slate-400">Won / Lost / Cancelled / Withdrawn</div>
              <div className="text-lg font-bold text-white mt-1">
                {learning.counts?.won || 0} / {learning.counts?.lost || 0} / {learning.counts?.cancelled || 0} / {learning.counts?.withdrawn || 0}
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
        <div className="flex items-center justify-between">
          <h3 className="text-sm font-bold text-white">Learning Recommendations (Human Review Required)</h3>
          <button
            onClick={handleGenerateRecommendations}
            disabled={loading}
            className="px-3 py-1.5 bg-cyan-600 hover:bg-cyan-500 text-white rounded-xl text-xs font-semibold flex items-center gap-1.5 disabled:opacity-50"
          >
            <Sparkles className="w-3.5 h-3.5" />
            Generate Insights
          </button>
        </div>
        {recommendations.length === 0 ? (
          <p className="text-xs text-slate-400">No learning recommendations generated yet.</p>
        ) : (
          <div className="space-y-2">
            {recommendations.map((rec: any) => (
              <div key={rec.id} className="p-4 bg-navy-850 border border-navy-700/60 rounded-xl text-xs space-y-2">
                <div className="flex items-center justify-between">
                  <span className="font-bold text-white flex items-center gap-1.5">
                    <CheckCircle2 className="w-3.5 h-3.5 text-cyan-400" />
                    {rec.pattern_category}
                  </span>
                  <span className="font-mono text-amber-400">{rec.status}</span>
                </div>
                <p className="text-slate-300">{rec.recommendation_text}</p>
                <p className="text-[11px] text-slate-400">{rec.reliability_notice}</p>
                {rec.status === 'pending_review' && (
                  <div className="flex gap-2 pt-1">
                    <button
                      onClick={() => handleReviewRecommendation(rec.id, 'approved')}
                      className="px-2.5 py-1 bg-emerald-600/20 hover:bg-emerald-600/30 text-emerald-300 rounded-lg flex items-center gap-1"
                    >
                      <ThumbsUp className="w-3 h-3" />
                      Approve
                    </button>
                    <button
                      onClick={() => handleReviewRecommendation(rec.id, 'rejected')}
                      className="px-2.5 py-1 bg-rose-600/20 hover:bg-rose-600/30 text-rose-300 rounded-lg flex items-center gap-1"
                    >
                      <ThumbsDown className="w-3 h-3" />
                      Reject
                    </button>
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
      </div>

      <div className="space-y-3">
        <h3 className="text-sm font-bold text-white">Recorded External Submissions</h3>
        {submissions.length === 0 ? (
          <p className="text-xs text-slate-400">No external bid submissions recorded yet.</p>
        ) : (
          <div className="space-y-2">
            {submissions.map((s: any) => (
              <div key={s.id} className="p-3 bg-navy-850 border border-navy-700/60 rounded-xl text-xs flex items-center justify-between">
                <div>
                  <span className="font-bold text-white">{s.submission_reference}</span>
                  <span className="ml-2 text-slate-400">{s.currency} {s.final_bid_amount}</span>
                </div>
                <span className="font-mono text-cyan-400">{s.has_outcome ? s.outcome : 'awaiting_outcome'}</span>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};
