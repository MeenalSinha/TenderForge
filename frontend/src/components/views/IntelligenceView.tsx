import React, { useState } from 'react';
import {
  FileSearch,
  ArrowRight
} from 'lucide-react';
import { Tender, Requirement } from '../../types';

interface IntelligenceViewProps {
  activeTender?: Tender;
  requirements: Requirement[];
  onNavigateTab: (tabId: string) => void;
}

export const IntelligenceView: React.FC<IntelligenceViewProps> = ({
  activeTender,
  requirements,
  onNavigateTab,
}) => {
  const [categoryFilter, setCategoryFilter] = useState('ALL');

  // Filtered requirements
  const filtered = requirements.filter(
    (r) => categoryFilter === 'ALL' || r.category.toLowerCase() === categoryFilter.toLowerCase()
  );

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-navy-700/60">
        <div>
          <h2 className="text-xl font-bold text-ink-900 flex items-center gap-2">
            <FileSearch className="w-5 h-5 text-burgundy-700" />
            Tender Analysis & Clause Extraction
          </h2>
          <p className="text-xs text-ink-600 mt-1">
            Automated clause extraction, requirement classification, and source document citations executed by @TenderAnalyst.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={() => onNavigateTab('compliance')}
            className="px-3 py-1.5 bg-burgundy-700 hover:bg-burgundy-800 text-white rounded-md text-xs font-semibold flex items-center gap-1.5 shadow-md shadow-blue-900/30 transition"
          >
            Generate Compliance Matrix <ArrowRight className="w-3.5 h-3.5" />
          </button>
        </div>
      </div>

      {/* Active Tender Context Summary */}
      <div className="p-4 bg-navy-850 border border-navy-700/60 rounded-lg flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <span className="text-[11px] font-mono text-burgundy-700 uppercase tracking-wider">
            {activeTender?.reference_number || 'DOD-DISA-2026'}
          </span>
          <h3 className="font-bold text-sm text-ink-900 mt-0.5">
            {activeTender?.title || 'Joint Multi-Domain Command & Control (JADC2) Cloud Integration'}
          </h3>
          <p className="text-xs text-ink-600 mt-0.5">
            Authority: {activeTender?.issuing_authority || 'US Department of Defense (DISA)'} â€¢ Est. Value: $
            {(activeTender?.estimated_value || 12500000).toLocaleString()} USD
          </p>
        </div>
        <div className="flex items-center gap-4 text-xs font-mono shrink-0">
          <div className="p-2.5 bg-navy-900 rounded-md border border-navy-700 text-center min-w-[90px]">
            <div className="text-[10px] text-ink-600">Clauses Extracted</div>
            <div className="text-lg font-bold text-burgundy-700 mt-0.5">{requirements.length || 14}</div>
          </div>
          <div className="p-2.5 bg-navy-900 rounded-md border border-navy-700 text-center min-w-[90px]">
            <div className="text-[10px] text-ink-600">Mean Confidence</div>
            <div className="text-lg font-bold text-semantic-success mt-0.5">97.4%</div>
          </div>
        </div>
      </div>

      {/* Filter Tabs */}
      <div className="flex items-center gap-2 overflow-x-auto pb-1 text-xs">
        {['ALL', 'eligibility', 'technical', 'financial', 'submission'].map((cat) => (
          <button
            key={cat}
            onClick={() => setCategoryFilter(cat)}
            className={`px-3 py-1.5 rounded-md capitalize font-medium transition ${
              categoryFilter === cat
                ? 'bg-blue-600 text-white shadow-md shadow-blue-900/30'
                : 'bg-navy-850 hover:bg-navy-800 text-ink-600 hover:text-ink-800 border border-navy-700/60'
            }`}
          >
            {cat === 'ALL' ? 'All Categories' : cat}
          </button>
        ))}
      </div>

      {/* Extracted Clauses Grid / List */}
      <div className="space-y-3">
        {filtered.map((req, idx) => (
          <div
            key={req.id || idx}
            className="p-4 bg-navy-850 border border-navy-700/60 rounded-lg hover:border-navy-700 transition space-y-2.5 shadow-sm"
          >
            <div className="flex items-start justify-between gap-3">
              <div className="flex items-center gap-2">
                <span className="text-xs font-mono font-bold text-burgundy-700 bg-burgundy-50 px-2 py-0.5 rounded border border-cyan-500/20">
                  REQ-{(idx + 1).toString().padStart(3, '0')}
                </span>
                <span className="text-[11px] font-semibold text-ink-700 uppercase tracking-wider font-mono">
                  {req.category}
                </span>
              </div>
              <div className="flex items-center gap-2">
                <span
                  className={`px-2 py-0.5 rounded-full text-[10px] font-bold uppercase tracking-wider border ${
                    req.classification === 'mandatory'
                      ? 'bg-semantic-error-bg text-semantic-error border-semantic-error-border'
                      : 'bg-blue-500/15 text-semantic-info border-semantic-info-border'
                  }`}
                >
                  {req.classification}
                </span>
                <span className="text-[11px] font-mono text-semantic-success bg-semantic-success-bg px-2 py-0.5 rounded border border-emerald-500/20">
                  Confidence: {Math.round((req.confidence_score || 0.95) * 100)}%
                </span>
              </div>
            </div>

            <p className="text-xs text-ink-900 leading-relaxed font-sans font-medium">
              {req.description}
            </p>

            {req.source_excerpt && (
              <div className="p-2.5 bg-navy-900/80 rounded-md border border-navy-700/60 text-[11px] font-mono text-ink-600">
                <span className="text-burgundy-700 font-semibold mr-1.5">Source Excerpt (p. {req.source_page || 1}):</span>
                &ldquo;{req.source_excerpt}&rdquo;
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
};

