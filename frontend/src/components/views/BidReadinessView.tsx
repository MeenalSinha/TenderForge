/* eslint-disable @typescript-eslint/no-explicit-any */
import React, { useCallback, useEffect, useState } from 'react';
import { ShieldCheck, Package, AlertTriangle, CheckCircle2, RefreshCw, ShieldAlert, Send, XCircle, Download } from 'lucide-react';
import { apiRequest } from '../../api/client';

interface BidReadinessViewProps {
  tenderId: string;
}

export const BidReadinessView: React.FC<BidReadinessViewProps> = ({ tenderId }) => {
  const [assessment, setAssessment] = useState<any>(null);
  const [packages, setPackages] = useState<any[]>([]);
  const [verificationResult, setVerificationResult] = useState<Record<string, any>>({});
  const [handoverRecipient, setHandoverRecipient] = useState('');
  const [handoverChannel, setHandoverChannel] = useState('encrypted_portal_upload');
  const [revokeReason, setRevokeReason] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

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
    setNotice(null);
    const res = await apiRequest(`/tenders/${tenderId}/bid-packages`, { method: 'POST' });
    if (res.success) {
      setNotice('Tamper-evident bid package generated.');
      await loadData();
    } else {
      setError(res.message || 'Package generation blocked or failed.');
    }
    setLoading(false);
  };

  const handleVerifyPackage = async (packageId: string) => {
    setError(null);
    const res = await apiRequest(`/bid-packages/${packageId}/verify`, { method: 'POST' });
    if (res.success && (res.data as any)?.verification) {
      setVerificationResult((prev) => ({ ...prev, [packageId]: (res.data as any).verification }));
    } else {
      setError(res.message || 'Package verification failed.');
    }
  };

  const handleHandoverPackage = async (packageId: string) => {
    if (!handoverRecipient.trim()) {
      setError('Enter a recipient name before recording handover.');
      return;
    }
    setError(null);
    const res = await apiRequest(`/bid-packages/${packageId}/handover`, {
      method: 'POST',
      body: JSON.stringify({
        recipient_name: handoverRecipient.trim(),
        handover_channel: handoverChannel,
      }),
    });
    if (res.success) {
      setNotice('Controlled human handover recorded. External buyer submission remains manual.');
      setHandoverRecipient('');
      await loadData();
    } else {
      setError(res.message || 'Handover failed.');
    }
  };

  const handleRevokePackage = async (packageId: string) => {
    if (revokeReason.trim().length < 5) {
      setError('Provide a revocation reason (minimum 5 characters).');
      return;
    }
    setError(null);
    const res = await apiRequest(`/bid-packages/${packageId}/revoke`, {
      method: 'POST',
      body: JSON.stringify({ reason: revokeReason.trim() }),
    });
    if (res.success) {
      setNotice('Package revoked.');
      setRevokeReason('');
      await loadData();
    } else {
      setError(res.message || 'Revocation failed.');
    }
  };

  const handleDownloadPackage = async (packageId: string, version: number) => {
    setError(null);
    try {
      const token = localStorage.getItem('tf_token');
      const resp = await fetch(`/api/v1/bid-packages/${packageId}/download`, {
        headers: token ? { Authorization: `Bearer ${token}` } : {},
      });
      if (!resp.ok) {
        const body = await resp.json().catch(() => ({}));
        setError(body?.detail || `Download failed (${resp.status}).`);
        return;
      }
      const blob = await resp.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `bid_package_v${version}.zip`;
      a.click();
      URL.revokeObjectURL(url);
    } catch (err: any) {
      setError(err?.message || 'Package download failed.');
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between border-b border-navy-700/60 pb-4">
        <div>
          <h2 className="text-xl font-bold text-ink-900 flex items-center gap-2">
            <ShieldCheck className="w-5 h-5 text-semantic-success" />
            Bid Readiness &amp; Controlled Handover
          </h2>
          <p className="text-xs text-ink-600 mt-1">
            Deterministic readiness gates and tamper-evident bid package manifest (external buyer submission remains manual).
          </p>
        </div>
        <div className="flex gap-2">
          <button
            onClick={handleAssess}
            disabled={loading}
            className="px-3.5 py-2 bg-burgundy-700 hover:bg-burgundy-800 text-white rounded-md text-xs font-semibold flex items-center gap-1.5 disabled:opacity-50"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
            Assess Readiness
          </button>
          <button
            onClick={handleGeneratePackage}
            disabled={loading}
            className="px-3.5 py-2 bg-semantic-success hover:opacity-90 text-ink-900 rounded-md text-xs font-semibold flex items-center gap-1.5 disabled:opacity-50"
          >
            <Package className="w-3.5 h-3.5" />
            Generate Package
          </button>
        </div>
      </div>

      {error && (
        <div className="p-3 bg-semantic-error-bg border border-semantic-error-border rounded-md text-xs text-semantic-error">
          {error}
        </div>
      )}

      {notice && (
        <div className="p-3 bg-semantic-success-bg border border-semantic-success-border rounded-md text-xs text-semantic-success">
          {notice}
        </div>
      )}

      {!assessment ? (
        <div className="p-6 bg-navy-850 border border-navy-700/60 rounded-lg text-xs text-ink-600">
          No readiness assessment recorded yet for this tender. Click &ldquo;Assess Readiness&rdquo; to evaluate all gates.
        </div>
      ) : (
        <div className="p-5 bg-navy-850 border border-navy-700/60 rounded-lg space-y-4">
          <div className="flex items-center justify-between">
            <span className="text-sm font-bold text-ink-900">Status: {assessment.overall_status}</span>
            <span className="text-xs font-mono text-ink-600">
              Proposal v{assessment.proposal_version} | Policy {assessment.policy_version}
            </span>
          </div>
          {assessment.blocking_reasons?.length > 0 && (
            <div className="space-y-1">
              {assessment.blocking_reasons.map((r: string, idx: number) => (
                <div key={idx} className="flex items-center gap-2 text-xs text-semantic-error">
                  <AlertTriangle className="w-3.5 h-3.5 shrink-0" />
                  <span>{r}</span>
                </div>
              ))}
            </div>
          )}
          {assessment.warnings?.length > 0 && (
            <div className="space-y-1">
              {assessment.warnings.map((w: any, idx: number) => (
                <div key={idx} className="flex items-center gap-2 text-xs text-semantic-warning">
                  <ShieldAlert className="w-3.5 h-3.5 shrink-0" />
                  <span>{w.domain}: {w.reason}</span>
                </div>
              ))}
            </div>
          )}
          {assessment.passed_checks?.length > 0 && (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-2">
              {assessment.passed_checks.map((c: any, idx: number) => (
                <div key={idx} className="flex items-center gap-2 text-xs text-semantic-success">
                  <CheckCircle2 className="w-3.5 h-3.5 shrink-0" />
                  <span>{c.domain}: {c.detail}</span>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      <div className="space-y-3">
        <h3 className="text-sm font-bold text-ink-900">Generated Bid Packages</h3>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-2 text-xs">
          <input
            type="text"
            placeholder="Handover recipient name"
            value={handoverRecipient}
            onChange={(e) => setHandoverRecipient(e.target.value)}
            className="px-3 py-2 bg-navy-900 border border-navy-700 rounded-md text-ink-900"
          />
          <input
            type="text"
            placeholder="Handover channel"
            value={handoverChannel}
            onChange={(e) => setHandoverChannel(e.target.value)}
            className="px-3 py-2 bg-navy-900 border border-navy-700 rounded-md text-ink-900"
          />
          <input
            type="text"
            placeholder="Revocation reason (min 5 chars)"
            value={revokeReason}
            onChange={(e) => setRevokeReason(e.target.value)}
            className="px-3 py-2 bg-navy-900 border border-navy-700 rounded-md text-ink-900"
          />
        </div>
        {packages.length === 0 ? (
          <p className="text-xs text-ink-600">No bid packages generated yet.</p>
        ) : (
          <div className="space-y-2">
            {packages.map((p: any) => (
              <div key={p.id} className="p-4 bg-navy-850 border border-navy-700/60 rounded-md space-y-2 text-xs">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <span className="font-bold text-ink-900">Package v{p.package_version}</span>
                    <span className="ml-2 font-mono text-burgundy-700">{p.status}</span>
                    <div className="text-[11px] font-mono text-ink-600 mt-1">SHA-256: {p.archive_sha256}</div>
                  </div>
                  <div className="flex flex-wrap gap-2">
                    <button
                      onClick={() => handleVerifyPackage(p.id)}
                      className="px-2.5 py-1.5 bg-navy-800 hover:bg-navy-700 text-ink-800 rounded-lg"
                    >
                      Verify
                    </button>
                    {p.status !== 'REVOKED' && p.status !== 'SUPERSEDED' && (
                      <button
                        onClick={() => handleDownloadPackage(p.id, p.package_version)}
                        className="px-2.5 py-1.5 bg-blue-600/20 hover:bg-blue-600/30 text-semantic-info rounded-lg flex items-center gap-1"
                      >
                        <Download className="w-3 h-3" />
                        Download
                      </button>
                    )}
                    {p.status === 'GENERATED' && (
                      <button
                        onClick={() => handleHandoverPackage(p.id)}
                        className="px-2.5 py-1.5 bg-emerald-600/20 hover:bg-emerald-600/30 text-semantic-success rounded-lg flex items-center gap-1"
                      >
                        <Send className="w-3 h-3" />
                        Handover
                      </button>
                    )}
                    {p.status !== 'REVOKED' && (
                      <button
                        onClick={() => handleRevokePackage(p.id)}
                        className="px-2.5 py-1.5 bg-rose-600/20 hover:bg-rose-600/30 text-semantic-error rounded-lg flex items-center gap-1"
                      >
                        <XCircle className="w-3 h-3" />
                        Revoke
                      </button>
                    )}
                  </div>
                </div>
                {verificationResult[p.id] && (
                  <div className={`text-[11px] font-mono ${verificationResult[p.id].valid ? 'text-semantic-success' : 'text-semantic-error'}`}>
                    {verificationResult[p.id].valid ? 'VERIFIED: Integrity intact.' : `INVALID: ${verificationResult[p.id].reason}`}
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};
