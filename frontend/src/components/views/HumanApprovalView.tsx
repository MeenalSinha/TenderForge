import React, { useState } from 'react';
import {
  FileCheck,
  Lock,
  ShieldCheck,
  ArrowRight,
  Calendar
} from 'lucide-react';
import { Tender, User } from '../../types';

interface HumanApprovalViewProps {
  user: User;
  activeTender?: Tender;
  onNavigateTab: (tabId: string) => void;
}

export const HumanApprovalView: React.FC<HumanApprovalViewProps> = ({
  user,
  activeTender,
  onNavigateTab,
}) => {
  const [signatureNotes, setSignatureNotes] = useState(
    'Proposal v2.1 thoroughly evaluated. All compliance clauses satisfied with verifiable ProofLink citations. Approved for formal submission to DISA.'
  );

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-navy-700/60">
        <div>
          <h2 className="text-xl font-bold text-ink-900 flex items-center gap-2">
            <FileCheck className="w-5 h-5 text-burgundy-700" />
            Human-in-the-Loop Approval Gate
          </h2>
          <p className="text-xs text-ink-600 mt-1">
            Mandatory human verification and cryptographic sign-off gate before legal proposal submission.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={() => onNavigateTab('deliverables')}
            className="px-3.5 py-1.5 bg-burgundy-700 hover:bg-burgundy-800 text-white rounded-md text-xs font-semibold flex items-center gap-1.5 shadow-md shadow-blue-900/30 transition"
          >
            Export Final Deliverables <ArrowRight className="w-3.5 h-3.5" />
          </button>
        </div>
      </div>

      {/* Approval Status Card */}
      <div className="p-6 bg-navy-850 border border-navy-700/60 rounded-lg shadow-card-subtle space-y-5">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-navy-700/60">
          <div className="flex items-center gap-3">
            <div className="w-12 h-12 rounded-lg bg-semantic-success-bg border border-semantic-success-border flex items-center justify-center text-semantic-success shrink-0">
              <ShieldCheck className="w-6 h-6" />
            </div>
            <div>
              <div className="text-base font-bold text-ink-900 flex items-center gap-2">
                Executive Approval: Formal Sign-Off Complete
                <span className="px-2 py-0.5 rounded-full text-xs font-mono font-bold bg-semantic-success-bg text-semantic-success border border-semantic-success-border">
                  Approved & Sealed
                </span>
              </div>
              <div className="text-xs text-ink-600 mt-0.5">
                Target: {activeTender?.title || 'Joint Multi-Domain Command & Control (JADC2) Cloud Integration'}
              </div>
            </div>
          </div>

          <div className="text-right">
            <span className="text-[10px] text-ink-600 uppercase tracking-wider font-mono">Sign-Off Date</span>
            <div className="text-xs font-bold text-ink-900 font-mono flex items-center gap-1 justify-end mt-0.5">
              <Calendar className="w-3.5 h-3.5 text-ink-600" />
              {new Date().toLocaleDateString('en-US', { year: 'numeric', month: 'short', day: 'numeric' })}
            </div>
          </div>
        </div>

        {/* Cryptographic Seal Details */}
        <div className="p-4 bg-navy-900 rounded-md border border-navy-700 space-y-3">
          <div className="flex items-center justify-between">
            <span className="text-xs font-mono font-bold text-burgundy-700 flex items-center gap-1.5">
              <Lock className="w-3.5 h-3.5" /> Cryptographic ECDSA Signature Seal
            </span>
            <span className="text-[11px] font-mono text-semantic-success bg-semantic-success-bg px-2 py-0.5 rounded border border-emerald-500/20">
              SHA-256 Digest Verified
            </span>
          </div>

          <div className="p-3 bg-navy-950 rounded-lg border border-navy-800 font-mono text-[11px] text-semantic-success break-all select-all">
            SEAL-2026-DISA-8841-APPROVED-0x98f4e2a1b9c704f6e3a1258d4107cb5294ae07d
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 text-xs pt-1">
            <div>
              <span className="text-ink-600 text-[10px] block">Approved By:</span>
              <span className="text-ink-900 font-semibold">{user.full_name || 'Admin Approver'}</span>
            </div>
            <div>
              <span className="text-ink-600 text-[10px] block">Role Authority:</span>
              <span className="text-burgundy-700 font-mono font-semibold">{user.role || 'Approver'}</span>
            </div>
            <div>
              <span className="text-ink-600 text-[10px] block">Organization:</span>
              <span className="text-ink-800">Apex Global Defense & IT Solutions</span>
            </div>
          </div>
        </div>

        {/* Signer Notes */}
        <div className="space-y-1.5">
          <label className="text-xs font-semibold text-ink-700">Approval Rationale & Audit Notes</label>
          <textarea
            value={signatureNotes}
            onChange={(e) => setSignatureNotes(e.target.value)}
            rows={3}
            className="w-full p-3 bg-navy-950 border border-navy-700 rounded-md text-xs text-ink-800 font-sans focus:outline-none focus:border-cyan-500"
          />
        </div>
      </div>
    </div>
  );
};

