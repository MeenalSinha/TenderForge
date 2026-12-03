/* eslint-disable @typescript-eslint/no-explicit-any */
import React, { useCallback, useEffect, useState } from 'react';
import { ShieldCheck, Package, AlertTriangle, CheckCircle2, RefreshCw } from 'lucide-react';
import { apiRequest } from '../../api/client';

interface BidReadinessViewProps {
  tenderId: string;
}

export const BidReadinessView: React.FC<BidReadinessViewProps> = ({ tenderId }) => {
  const [assessment, setAssessment] = useState<any>(null);
  const [packages, setPackages] = useState<any[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    if (!tenderId) return;
    setLoading(true);
    setError(null);
    try {
      const [rRes, pRes] = await Promise.all([
        apiRequest(`/tenders/${tenderId}/readiness`),
        apiRequest(`/tenders/${tenderId}/bid-packages`),
      ]);
      if (rRes.success && (rRes.data as any)?.assessment) {
        setAssessment((rRes.data as any).assessment);
      }
      if (pRes.success && (pRes.data as any)?.packages) {
        setPackages((pRes.data as any).packages);
      }
    } catch (err: any) {
      setError(err?.message || 'Failed to load readiness data.');
    } finally {
      setLoading(false);
    }
  }, [tenderId]);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  const handleAssess = async () => {
    setLoading(true);
    setError(null);
    const res = await apiRequest(`/tenders/${tenderId}/readiness-assessments`, { method: 'POST' });
    if (res.success && (res.data as any)?.assessment) {
      setAssessment((res.data as any).assessment);
    } else {
      setError(res.message || 'Readiness assessment failed.');
    }
    setLoading(false);
  };

  const handleGeneratePackage = async () => {
    setLoading(true);
    setError(null);
    const res = await apiRequest(`/tenders/${tenderId}/bid-packages`, { method: 'POST' });
    if (res.success) {
      await loadData();
    } else {
      setError(res.message || 'Package generation blocked or failed.');
    }
    setLoading(false);
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between border-b border-navy-700/60 pb-4">
        <div>
          <h2 className="text-xl font-bold text-white flex items-center gap-2">
            <ShieldCheck className="w-5 h-5 text-emerald-400" />
            Bid Readiness &amp; Controlled Handover
          </h2>
          <p className="text-xs text-slate-400 mt-1">
            Deterministic readiness gates and tamper-evident bid package manifest (external buyer submission remains manual).
          </p>
        </div>
        <div className="flex gap-2">
          <button
            onClick={handleAssess}
            disabled={loading}
            className="px-3.5 py-2 bg-blue-600 hover:bg-blue-500 text-white rounded-xl text-xs font-semibold flex items-center gap-1.5 disabled:opacity-50"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
            Assess Readiness
          </button>
          <button
            onClick={handleGeneratePackage}
            disabled={loading}
            className="px-3.5 py-2 bg-emerald-600 hover:bg-emerald-500 text-white rounded-xl text-xs font-semibold flex items-center gap-1.5 disabled:opacity-50"
          >
            <Package className="w-3.5 h-3.5" />
            Generate Package
          </button>
        </div>
      </div>

      {error && (
        <div className="p-3 bg-rose-500/10 border border-rose-500/30 rounded-xl text-xs text-rose-300">
          {error}
        </div>
      )}

      {!assessment ? (
        <div className="p-6 bg-navy-850 border border-navy-700/60 rounded-2xl text-xs text-slate-400">
          No readiness assessment recorded yet for this tender. Click &ldquo;Assess Readiness&rdquo; to evaluate all gates.
        </div>
      ) : (
        <div className="p-5 bg-navy-850 border border-navy-700/60 rounded-2xl space-y-4">
          <div className="flex items-center justify-between">
            <span className="text-sm font-bold text-white">Status: {assessment.overall_status}</span>
            <span className="text-xs font-mono text-slate-400">
              Proposal v{assessment.proposal_version} | Policy {assessment.policy_version}
            </span>
          </div>
          {assessment.blocking_reasons?.length > 0 && (
            <div className="space-y-1">
              {assessment.blocking_reasons.map((r: string, idx: number) => (
                <div key={idx} className="flex items-center gap-2 text-xs text-rose-400">
                  <AlertTriangle className="w-3.5 h-3.5 shrink-0" />
                  <span>{r}</span>
                </div>
              ))}
            </div>
          )}
          {assessment.passed_checks?.length > 0 && (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-2">
              {assessment.passed_checks.map((c: any, idx: number) => (
                <div key={idx} className="flex items-center gap-2 text-xs text-emerald-400">
                  <CheckCircle2 className="w-3.5 h-3.5 shrink-0" />
                  <span>{c.domain}: {c.detail}</span>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      <div className="space-y-3">
        <h3 className="text-sm font-bold text-white">Generated Bid Packages</h3>
        {packages.length === 0 ? (
          <p className="text-xs text-slate-400">No bid packages generated yet.</p>
        ) : (
          <div className="space-y-2">
            {packages.map((p: any) => (
              <div key={p.id} className="p-4 bg-navy-850 border border-navy-700/60 rounded-xl flex items-center justify-between text-xs">
                <div>
                  <span className="font-bold text-white">Package v{p.package_version}</span>
                  <span className="ml-2 font-mono text-cyan-400">{p.status}</span>
                  <div className="text-[11px] font-mono text-slate-400 mt-1">SHA-256: {p.archive_sha256}</div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};
