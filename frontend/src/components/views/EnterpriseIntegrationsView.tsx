/* eslint-disable @typescript-eslint/no-explicit-any */
import React, { useCallback, useEffect, useState } from 'react';
import { Share2, KeyRound, Webhook, AlertTriangle } from 'lucide-react';
import { apiRequest } from '../../api/client';

interface EnterpriseIntegrationsViewProps {
  organizationId: string;
}

export const EnterpriseIntegrationsView: React.FC<EnterpriseIntegrationsViewProps> = ({
  organizationId,
}) => {
  const [integrations, setIntegrations] = useState<any[]>([]);
  const [apiKeys, setApiKeys] = useState<any[]>([]);
  const [webhooks, setWebhooks] = useState<any[]>([]);
  const [newKeySecret, setNewKeySecret] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    if (!organizationId) return;
    setError(null);
    const [iRes, kRes, wRes] = await Promise.all([
      apiRequest(`/enterprise-integrations?organization_id=${organizationId}`),
      apiRequest(`/enterprise-integrations/api-keys?organization_id=${organizationId}`),
      apiRequest(`/enterprise-integrations/webhooks?organization_id=${organizationId}`),
    ]);
    if (iRes.success && (iRes.data as any)?.integrations) setIntegrations((iRes.data as any).integrations);
    if (kRes.success && (kRes.data as any)?.api_keys) setApiKeys((kRes.data as any).api_keys);
    if (wRes.success && (wRes.data as any)?.webhooks) setWebhooks((wRes.data as any).webhooks);
    if (!iRes.success) setError(iRes.message || 'Failed to load enterprise integrations.');
  }, [organizationId]);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  const handleCreateKey = async () => {
    setError(null);
    const res = await apiRequest(`/enterprise-integrations/api-keys?organization_id=${organizationId}`, {
      method: 'POST',
      body: JSON.stringify({ name: `API Key ${apiKeys.length + 1}`, scopes: ['read:portfolio'] }),
    });
    if (res.success && (res.data as any)?.secret_once) {
      setNewKeySecret((res.data as any).secret_once);
      await loadData();
    } else {
      setError(res.message || 'Failed to create API key.');
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between border-b border-navy-700/60 pb-4">
        <div>
          <h2 className="text-xl font-bold text-ink-900 flex items-center gap-2">
            <Share2 className="w-5 h-5 text-burgundy-700" />
            Enterprise Integrations &amp; API Ecosystem
          </h2>
          <p className="text-xs text-ink-600 mt-1">
            SSRF-protected enterprise connectors, scoped API keys, and HMAC-signed webhook subscriptions.
          </p>
        </div>
        <button
          onClick={handleCreateKey}
          className="px-3.5 py-2 bg-burgundy-700 hover:bg-burgundy-800 text-white rounded-md text-xs font-semibold flex items-center gap-1.5"
        >
          <KeyRound className="w-3.5 h-3.5" />
          Issue API Key
        </button>
      </div>

      {error && (
        <div className="p-3 bg-semantic-error-bg border border-semantic-error-border rounded-md text-xs text-semantic-error flex items-center gap-2">
          <AlertTriangle className="w-4 h-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {newKeySecret && (
        <div className="p-3 bg-semantic-success-bg border border-semantic-success-border rounded-md text-xs text-semantic-success font-mono">
          Copy secret now (shown once): {newKeySecret}
        </div>
      )}

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-xs">
        <div className="p-4 bg-navy-850 border border-navy-700/60 rounded-md">
          <div className="font-bold text-ink-900 mb-2">Configured Integrations ({integrations.length})</div>
          {integrations.map((i) => (
            <div key={i.id} className="py-1.5 border-b border-navy-800 flex justify-between">
              <span className="text-ink-800">{i.name} ({i.category})</span>
              <span className="font-mono text-semantic-warning">{i.health_status}</span>
            </div>
          ))}
        </div>
        <div className="p-4 bg-navy-850 border border-navy-700/60 rounded-md">
          <div className="font-bold text-ink-900 mb-2 flex items-center gap-1.5">
            <KeyRound className="w-3.5 h-3.5 text-burgundy-700" /> API Keys ({apiKeys.length})
          </div>
          {apiKeys.map((k) => (
            <div key={k.id} className="py-1.5 border-b border-navy-800 flex justify-between">
              <span className="text-ink-800">{k.name} ({k.key_prefix}...)</span>
              <span className="font-mono text-burgundy-700">{k.status}</span>
            </div>
          ))}
        </div>
        <div className="p-4 bg-navy-850 border border-navy-700/60 rounded-md">
          <div className="font-bold text-ink-900 mb-2 flex items-center gap-1.5">
            <Webhook className="w-3.5 h-3.5 text-burgundy-700" /> Webhooks ({webhooks.length})
          </div>
          {webhooks.map((w) => (
            <div key={w.id} className="py-1.5 border-b border-navy-800 flex justify-between">
              <span className="text-ink-800 truncate max-w-[180px]">{w.target_url}</span>
              <span className="font-mono text-semantic-success">{w.is_active ? 'active' : 'revoked'}</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};
