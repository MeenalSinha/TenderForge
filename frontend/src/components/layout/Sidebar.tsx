import React, { useState } from 'react';
import {
  LayoutDashboard,
  Briefcase,
  Compass,
  FileSearch,
  CheckSquare,
  Crosshair,
  ShieldAlert,
  Library,
  Link2,
  FileText,
  DollarSign,
  Scale,
  AlertTriangle,
  FileCheck,
  PackageCheck,
  Zap,
  Bot,
  History,
  Share2,
  Activity,
  FileDiff,
  TrendingUp,
  Award,
  GraduationCap,
  BookOpen,
  Bell,
  BarChart3,
  Building,
  Users,
  Settings,
  ChevronDown,
  ChevronRight,
  PanelLeftClose,
  PanelLeftOpen,
} from 'lucide-react';
import { BrandLogo } from '../common/BrandLogo';

export interface NavGroup {
  id: string;
  label: string;
  items: {
    id: string;
    label: string;
    icon: React.ComponentType<{ className?: string }>;
  }[];
}

interface SidebarProps {
  activeTab: string;
  onSelectTab: (tabId: string) => void;
  switchStatus: {
    status?: string;
    message?: string;
    mesh_connected?: boolean;
    internal_broker_active?: boolean;
    agents_registered?: number;
    tools_registered?: number;
  };
  organizationName?: string;
  collapsed?: boolean;
  onToggleCollapse?: () => void;
  mobileOpen?: boolean;
  onCloseMobile?: () => void;
}

export const NAV_GROUPS: NavGroup[] = [
  {
    id: 'workspace',
    label: 'Workspace',
    items: [
      { id: 'dashboard', label: 'Dashboard', icon: LayoutDashboard },
      { id: 'opportunities', label: 'Opportunities', icon: Compass },
      { id: 'portfolio', label: 'Tenders', icon: Briefcase },
      { id: 'portfolio_intelligence', label: 'Portfolio', icon: TrendingUp },
      { id: 'sources', label: 'Connectors', icon: Share2 },
    ],
  },
  {
    id: 'intelligence',
    label: 'Intelligence',
    items: [
      { id: 'intelligence', label: 'Document Intelligence', icon: FileSearch },
      { id: 'agent_activity', label: 'AI Agents', icon: Bot },
      { id: 'evidence', label: 'Evidence Library', icon: Library },
      { id: 'prooflink', label: 'ProofLink', icon: Link2 },
      { id: 'compliance', label: 'Compliance', icon: ShieldAlert },
      { id: 'knowledge', label: 'Knowledge Library', icon: BookOpen },
      { id: 'market', label: 'Market Intelligence', icon: BarChart3 },
      { id: 'competitors', label: 'Competitor Benchmarks', icon: Award },
    ],
  },
  {
    id: 'bid_management',
    label: 'Bid Management',
    items: [
      { id: 'requirements', label: 'Requirements & Criteria', icon: CheckSquare },
      { id: 'bid_decision', label: 'Bid / No-Bid Strategy', icon: Crosshair },
      { id: 'proposal', label: 'Proposal Studio', icon: FileText },
      { id: 'financial', label: 'Financial Workspace', icon: DollarSign },
      { id: 'bid_audit', label: 'Independent Bid Audit', icon: Scale },
      { id: 'risks', label: 'Risk Management', icon: AlertTriangle },
      { id: 'human_approval', label: 'Human Approvals', icon: FileCheck },
      { id: 'bid_readiness', label: 'Bid Readiness', icon: PackageCheck },
      { id: 'deliverables', label: 'Bid Packages', icon: PackageCheck },
      { id: 'bid_outcomes', label: 'Bid Outcomes', icon: BarChart3 },
      { id: 'bid_learning', label: 'Closed-Loop Learning', icon: GraduationCap },
    ],
  },
  {
    id: 'monitoring',
    label: 'Monitoring',
    items: [
      { id: 'amendments', label: 'Amendments', icon: FileDiff },
      { id: 'monitoring', label: 'Tender Monitoring', icon: Activity },
      { id: 'deadlines', label: 'Deadlines & Alerts', icon: Bell },
      { id: 'war_room', label: 'Switch War Room', icon: Zap },
      { id: 'workflow_history', label: 'Workflow History', icon: History },
    ],
  },
  {
    id: 'administration',
    label: 'Administration',
    items: [
      { id: 'enterprise_integrations', label: 'Integrations', icon: Share2 },
      { id: 'team', label: 'Team Management', icon: Users },
      { id: 'org_profile', label: 'Organization Profile', icon: Building },
      { id: 'governance_admin', label: 'Governance & Audit', icon: ShieldAlert },
      { id: 'analytics', label: 'Analytics & Reports', icon: BarChart3 },
      { id: 'operational_readiness', label: 'Operational Readiness', icon: Activity },
      { id: 'settings', label: 'Settings', icon: Settings },
    ],
  },
];

export const Sidebar: React.FC<SidebarProps> = ({
  activeTab,
  onSelectTab,
  switchStatus,
  organizationName = '',
  collapsed = false,
  onToggleCollapse,
  mobileOpen = false,
  onCloseMobile,
}) => {
  const [expandedGroups, setExpandedGroups] = useState<Record<string, boolean>>({
    workspace: true,
    intelligence: true,
    bid_management: true,
    monitoring: true,
    administration: true,
  });

  const toggleGroup = (groupId: string) => {
    setExpandedGroups((prev) => ({
      ...prev,
      [groupId]: !prev[groupId],
    }));
  };

  const handleItemClick = (itemId: string) => {
    onSelectTab(itemId);
    if (onCloseMobile) {
      onCloseMobile();
    }
  };

  const isBrokerActive = switchStatus.internal_broker_active || switchStatus.status === 'connected';

  return (
    <>
      {mobileOpen && (
        <div
          onClick={onCloseMobile}
          className="fixed inset-0 bg-ink-900/35 z-40 lg:hidden"
          aria-hidden="true"
        />
      )}

      <aside
        aria-label="Primary Navigation"
        className={`bg-canvas-sidebar border-r border-warm-200 flex flex-col justify-between shrink-0 transition-all duration-200 z-50 select-none ${
          collapsed ? 'w-16' : 'w-64'
        } ${
          mobileOpen ? 'translate-x-0' : '-translate-x-full lg:translate-x-0'
        } fixed lg:static inset-y-0 left-0`}
      >
        <div className="flex flex-col min-h-0 flex-1">
          <div className="h-14 px-4 border-b border-warm-200 flex items-center justify-between shrink-0">
            <BrandLogo collapsed={collapsed} />
            {onToggleCollapse && (
              <button
                type="button"
                onClick={onToggleCollapse}
                aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
                className="hidden lg:inline-flex p-1.5 rounded text-ink-500 hover:text-ink-900 hover:bg-warm-200/60"
              >
                {collapsed ? <PanelLeftOpen className="w-4 h-4" /> : <PanelLeftClose className="w-4 h-4" />}
              </button>
            )}
          </div>

          <nav className="flex-1 overflow-y-auto px-2.5 py-3 space-y-4">
            {NAV_GROUPS.map((group) => {
              const isExpanded = expandedGroups[group.id] ?? true;
              return (
                <div key={group.id}>
                  {!collapsed && (
                    <button
                      type="button"
                      onClick={() => toggleGroup(group.id)}
                      aria-expanded={isExpanded}
                      className="w-full flex items-center justify-between px-2 py-1 text-[11px] font-semibold uppercase tracking-wider text-ink-500 hover:text-ink-800"
                    >
                      <span>{group.label}</span>
                      {isExpanded ? (
                        <ChevronDown className="w-3.5 h-3.5" aria-hidden="true" />
                      ) : (
                        <ChevronRight className="w-3.5 h-3.5" aria-hidden="true" />
                      )}
                    </button>
                  )}

                  {(isExpanded || collapsed) && (
                    <ul className="mt-1 space-y-0.5">
                      {group.items.map((item) => {
                        const Icon = item.icon;
                        const active = activeTab === item.id;
                        return (
                          <li key={item.id}>
                            <button
                              type="button"
                              onClick={() => handleItemClick(item.id)}
                              title={collapsed ? item.label : undefined}
                              aria-current={active ? 'page' : undefined}
                              className={`w-full flex items-center gap-2.5 px-2.5 py-1.5 rounded-md text-[13px] transition-colors ${
                                active
                                  ? 'bg-burgundy-50 text-burgundy-700 font-semibold border-l-2 border-burgundy-700 rounded-l-none'
                                  : 'text-ink-700 hover:bg-warm-200/60 hover:text-ink-900 font-medium'
                              }`}
                            >
                              <Icon
                                className={`w-4 h-4 shrink-0 ${
                                  active ? 'text-burgundy-700' : 'text-ink-500'
                                }`}
                              />
                              {!collapsed && <span className="truncate">{item.label}</span>}
                            </button>
                          </li>
                        );
                      })}
                    </ul>
                  )}
                </div>
              );
            })}
          </nav>
        </div>

        {!collapsed && (
          <div className="p-3 border-t border-warm-200 text-[11px] text-ink-600 space-y-1 shrink-0 bg-canvas-muted">
            {organizationName && (
              <div className="font-medium text-ink-800 truncate">{organizationName}</div>
            )}
            <div className="flex items-center gap-1.5">
              <span
                className={`w-2 h-2 rounded-full ${
                  isBrokerActive ? 'bg-semantic-success' : 'bg-semantic-warning'
                }`}
                aria-hidden="true"
              />
              <span>{isBrokerActive ? 'Agent Broker Active' : 'Broker Standby'}</span>
            </div>
          </div>
        )}
      </aside>
    </>
  );
};
