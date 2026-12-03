/* eslint-disable @typescript-eslint/no-explicit-any */
import React, { useCallback, useEffect, useState } from 'react';
import { Activity, ShieldCheck, DatabaseBackup, AlertTriangle } from 'lucide-react';
import { apiRequest } from '../../api/client';

interface OperationalReadinessViewProps {
  organizationId: string;
}

export const OperationalReadinessView: React.FC<OperationalReadinessViewProps> = ({
  organizationId,
}) => {
  const [summary, setSummary] = useState<any>(null);
  const [preflight, setPreflight] = useState<any>(null);
  const [backupMsg, setBackupMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    if (!organizationId) return;
    setError(null);
    const [sRes, pRes] = await Promise.all([
      apiRequest(`/operations/summary?organization_id=${organizationId}`),
      apiRequest('/operations/release-preflight'),
    ]);
    if (sRes.success && sRes.data) setSummary(sRes.data);
    if (pRes.success && pRes.data) setPreflight(pRes.data);
    if (!sRes.success) setError(sRes.message || 'Admin privileges required for operational diagnostics.');
  }, [organizationId]);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  const handleRunBackupVerify = async () => {
    setError(null);
    setBackupMsg(null);
    const res = await apiRequest(`/operations/backups/verify?organization_id=${organizationId}`, {
      method: 'POST',
    });
    if (res.success && (res.data as any)?.backup) {
      const b = (res.data as any).backup;
      setBackupMsg(`Backup ${b.id} verified=${b.restore_verified} (SHA-256: ${b.checksum_sha256.slice(0, 12)}...)`);
      await loadData();
    } else {
      setError(res.message || 'Backup verification failed.');
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between border-b border-navy-700/60 pb-4">
        <div>
          <h2 className="text-xl font-bold text-ink-900 flex items-center gap-2">
            <Activity className="w-5 h-5 text-semantic-success" />
            Operational &amp; Release Readiness
          </h2>
          <p className="text-xs text-ink-600 mt-1">
            Job/connector/webhook health, isolated backup restore verification, and production preflight checks.
          </p>
        </div>
        <button
          onClick={handleRunBackupVerify}
          className="px-3.5 py-2 bg-semantic-success hover:opacity-90 text-ink-900 rounded-md text-xs font-semibold flex items-center gap-1.5"
        >
          <DatabaseBackup className="w-3.5 h-3.5" />
          Verify Backup Restore
        </button>
      </div>

      {error && (
        <div className="p-3 bg-semantic-error-bg border border-semantic-error-border rounded-md text-xs text-semantic-error flex items-center gap-2">
          <AlertTriangle className="w-4 h-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {backupMsg && (
        <div className="p-3 bg-semantic-success-bg border border-semantic-success-border rounded-md text-xs text-semantic-success font-mono">
          {backupMsg}
        </div>
      )}

      {summary && (
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-xs">
          <div className="p-4 bg-navy-850 border border-navy-700/60 rounded-md">
            <div className="text-ink-600">Queued / Failed Jobs</div>
            <div className="text-lg font-bold text-ink-900 mt-1">
              {summary.jobs?.queued_or_running} / {summary.jobs?.failed}
            </div>
          </div>
          <div className="p-4 bg-navy-850 border border-navy-700/60 rounded-md">
            <div className="text-ink-600">Failed Connectors</div>
            <div className="text-lg font-bold text-ink-900 mt-1">{summary.connectors?.failed_runs}</div>
          </div>
          <div className="p-4 bg-navy-850 border border-navy-700/60 rounded-md">
            <div className="text-ink-600">Dead-Letter Webhooks</div>
            <div className="text-lg font-bold text-ink-900 mt-1">{summary.webhooks?.dead_letter}</div>
          </div>
          <div className="p-4 bg-navy-850 border border-navy-700/60 rounded-md">
            <div className="text-ink-600">Environment / Version</div>
            <div className="text-lg font-bold text-burgundy-700 mt-1">
              {summary.environment} v{summary.app_version}
            </div>
          </div>
        </div>
      )}

      {preflight && (
        <div className="p-4 bg-navy-850 border border-navy-700/60 rounded-md space-y-2 text-xs">
          <div className="font-bold text-ink-900 flex items-center gap-1.5">
            <ShieldCheck className="w-4 h-4 text-semantic-success" />
            Release Preflight ({preflight.ready_for_release ? 'READY' : 'ATTENTION_REQUIRED'})
          </div>
          {preflight.checks?.map((c: any) => (
            <div key={c.check} className="flex justify-between py-1 border-b border-navy-800">
              <span className="text-ink-700 font-mono">{c.check}</span>
              <span className={c.passed ? 'text-semantic-success' : 'text-semantic-error'}>
                {c.passed ? 'PASS' : 'FAIL'}
              </span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
