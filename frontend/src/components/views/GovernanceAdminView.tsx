/* eslint-disable @typescript-eslint/no-explicit-any */
import React, { useCallback, useEffect, useState } from 'react';
import { Shield, Lock, FileCheck2, AlertTriangle } from 'lucide-react';
import { apiRequest } from '../../api/client';

interface GovernanceAdminViewProps {
  organizationId: string;
}

export const GovernanceAdminView: React.FC<GovernanceAdminViewProps> = ({ organizationId }) => {
  const [policies, setPolicies] = useState<any[]>([]);
  const [holds, setHolds] = useState<any[]>([]);
  const [controls, setControls] = useState<any[]>([]);
  const [auditInfo, setAuditInfo] = useState<any>(null);
  const [error, setError] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    if (!organizationId) return;
    setError(null);
    const [pRes, hRes, cRes, aRes] = await Promise.all([
      apiRequest(`/governance/policies?organization_id=${organizationId}`),
      apiRequest(`/governance/legal-holds?organization_id=${organizationId}`),
      apiRequest(`/governance/controls?organization_id=${organizationId}`),
      apiRequest(`/governance/audit-events?organization_id=${organizationId}`),
    ]);
    if (pRes.success && (pRes.data as any)?.policies) setPolicies((pRes.data as any).policies);
    if (hRes.success && (hRes.data as any)?.legal_holds) setHolds((hRes.data as any).legal_holds);
    if (cRes.success && (cRes.data as any)?.controls) setControls((cRes.data as any).controls);
    if (aRes.success && aRes.data) setAuditInfo(aRes.data);
    if (!pRes.success) setError(pRes.message || 'Failed to load governance data.');
  }, [organizationId]);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  return (
    <div className="space-y-6">
      <div className="border-b border-navy-700/60 pb-4">
        <h2 className="text-xl font-bold text-white flex items-center gap-2">
          <Shield className="w-5 h-5 text-emerald-400" />
          Enterprise Governance, Compliance &amp; Audit
        </h2>
        <p className="text-xs text-slate-400 mt-1">
          Versioned policies, segregation-of-duties controls, legal holds, and SHA-256 hash-chained audit logs.
        </p>
      </div>

      {error && (
        <div className="p-3 bg-rose-500/10 border border-rose-500/30 rounded-xl text-xs text-rose-300 flex items-center gap-2">
          <AlertTriangle className="w-4 h-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {auditInfo?.chain_verification && (
        <div className="p-3 bg-navy-900 border border-navy-700/60 rounded-xl text-xs flex items-center justify-between">
          <span className="text-slate-300">Audit Hash-Chain Integrity</span>
          <span className={`font-mono ${auditInfo.chain_verification.valid ? 'text-emerald-400' : 'text-rose-400'}`}>
            {auditInfo.chain_verification.valid
              ? `VALID (${auditInfo.chain_verification.checked_events} events)`
              : `BROKEN: ${auditInfo.chain_verification.reason}`}
          </span>
        </div>
      )}

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-xs">
        <div className="p-4 bg-navy-850 border border-navy-700/60 rounded-xl">
          <div className="font-bold text-white mb-2">Versioned Policies ({policies.length})</div>
          {policies.map((p) => (
            <div key={p.id} className="py-1.5 border-b border-navy-800 flex justify-between">
              <span className="text-slate-200">{p.policy_name} v{p.version_number}</span>
              <span className="font-mono text-cyan-400">{p.is_active ? 'active' : 'superseded'}</span>
            </div>
          ))}
        </div>
        <div className="p-4 bg-navy-850 border border-navy-700/60 rounded-xl">
          <div className="font-bold text-white mb-2 flex items-center gap-1.5">
            <Lock className="w-3.5 h-3.5 text-amber-400" /> Legal Holds ({holds.length})
          </div>
          {holds.map((h) => (
            <div key={h.id} className="py-1.5 border-b border-navy-800 flex justify-between">
              <span className="text-slate-200">{h.resource_type}: {h.resource_id}</span>
              <span className="font-mono text-amber-300">{h.is_active ? 'HOLD' : 'released'}</span>
            </div>
          ))}
        </div>
        <div className="p-4 bg-navy-850 border border-navy-700/60 rounded-xl">
          <div className="font-bold text-white mb-2 flex items-center gap-1.5">
            <FileCheck2 className="w-3.5 h-3.5 text-emerald-400" /> Control Mappings ({controls.length})
          </div>
          {controls.map((c) => (
            <div key={c.id} className="py-1.5 border-b border-navy-800 flex justify-between">
              <span className="text-slate-200">{c.framework} {c.control_id}</span>
              <span className="font-mono text-slate-400">{c.control_layer}</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};
