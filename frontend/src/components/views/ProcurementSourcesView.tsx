/* eslint-disable @typescript-eslint/no-explicit-any */
import React, { useState } from 'react';
import {
  Share2,
  RefreshCw,
  CheckCircle2,
  Plus
} from 'lucide-react';

interface ProcurementSourcesViewProps {
  sources?: any[];
  onSync?: (sourceId: string) => Promise<void> | void;
  onConnect?: () => void;
}

export const ProcurementSourcesView: React.FC<ProcurementSourcesViewProps> = ({
  sources = [],
  onSync,
  onConnect,
}) => {
  const [syncing, setSyncing] = useState<string | null>(null);

  const items = sources;

  const handleSync = async (id: string) => {
    if (!onSync) return;
    setSyncing(id);
    try {
      await onSync(id);
    } finally {
      setSyncing(null);
    }
  };

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-navy-700/60">
        <div>
          <h2 className="text-xl font-bold text-ink-900 flex items-center gap-2">
            <Share2 className="w-5 h-5 text-burgundy-700" />
            Procurement Source Connectors & Feed Ingestion
          </h2>
          <p className="text-xs text-ink-600 mt-1">
            Automated integrations with global procurement portals, e-tendering gateways, and government public registries.
          </p>
        </div>
        <button
          onClick={() => onConnect?.()}
          className="px-3.5 py-2 bg-burgundy-700 hover:bg-burgundy-800 text-white rounded-md text-xs font-semibold flex items-center gap-1.5 shadow-md shadow-blue-900/30 transition"
        >
          <Plus className="w-3.5 h-3.5" /> Connect Portal Feed
        </button>
      </div>

      {/* Empty State */}
      {items.length === 0 ? (
        <div className="p-8 bg-navy-850 border border-navy-700/60 rounded-lg text-center space-y-2">
          <p className="text-sm font-semibold text-ink-900">No procurement sources configured</p>
          <p className="text-xs text-ink-600">
            Configure an OCDS, government portal, or manual import connector via the Procurement Sources API to begin ingesting opportunities.
          </p>
        </div>
      ) : (
      /* Sources Grid */
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {items.map((src: any) => (
          <div
            key={src.id}
            className="p-5 bg-navy-850 border border-navy-700/60 rounded-lg shadow-lg flex flex-col justify-between space-y-4 hover:border-navy-700 transition"
          >
            <div>
              <div className="flex items-start justify-between gap-2">
                <div>
                  <h3 className="font-bold text-sm text-ink-900">{src.name}</h3>
                  <span className="text-[11px] font-mono text-burgundy-700 font-semibold">{src.connector_type}</span>
                </div>
                <span className="px-2.5 py-0.5 rounded-full text-[10px] font-bold font-mono bg-semantic-success-bg text-semantic-success border border-semantic-success-border flex items-center gap-1">
                  <CheckCircle2 className="w-3 h-3" /> {src.status || 'ACTIVE'}
                </span>
              </div>

              <div className="text-xs text-ink-700 mt-2 font-mono">
                Jurisdiction: <span className="text-ink-900">{src.region}</span>
              </div>
            </div>

            <div className="pt-3 border-t border-navy-700/60 flex items-center justify-between text-xs font-mono">
              <div className="text-ink-600">
                <span>Last Sync: {src.last_sync_at || 'Just now'}</span>
                <span className="block text-[10px] text-ink-500">
                  {src.records_synced || 0} notices ingested
                </span>
              </div>
              <button
                onClick={() => handleSync(src.id)}
                disabled={syncing === src.id}
                className="px-3 py-1.5 bg-navy-900 hover:bg-navy-800 text-burgundy-700 hover:text-burgundy-700 rounded-lg border border-navy-700 flex items-center gap-1.5 transition disabled:opacity-50"
              >
                <RefreshCw className={`w-3.5 h-3.5 ${syncing === src.id ? 'animate-spin' : ''}`} />
                {syncing === src.id ? 'Syncing...' : 'Sync Now'}
              </button>
            </div>
          </div>
        ))}
      </div>
      )}
    </div>
  );
};

