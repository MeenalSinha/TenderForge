import React, { useState } from 'react';
import {
  Bell,
  Search,
  Briefcase,
  ChevronDown,
  LogOut,
  UserCheck,
  Building,
  Menu,
  X,
} from 'lucide-react';
import { Tender, User, Organization } from '../../types';

interface HeaderProps {
  user: User;
  tenders: Tender[];
  activeTenderId: string | null;
  onSelectTender: (id: string) => void;
  organizations: Organization[];
  selectedOrgId: string | null;
  onSelectOrg: (id: string) => void;
  unreadCount?: number;
  onLogout: () => void;
  searchQuery: string;
  onSearchChange: (q: string) => void;
  onOpenNotifications?: () => void;
  onToggleMobileMenu?: () => void;
  mobileMenuOpen?: boolean;
}

export const Header: React.FC<HeaderProps> = ({
  user,
  tenders,
  activeTenderId,
  onSelectTender,
  organizations,
  selectedOrgId,
  onSelectOrg,
  unreadCount = 0,
  onLogout,
  searchQuery,
  onSearchChange,
  onOpenNotifications,
  onToggleMobileMenu,
  mobileMenuOpen = false,
}) => {
  const [profileOpen, setProfileOpen] = useState(false);

  const activeTender = tenders.find((t) => t.id === activeTenderId) || tenders[0];

  const initials = user.full_name
    ? user.full_name
        .split(' ')
        .map((n) => n[0])
        .join('')
        .toUpperCase()
        .slice(0, 2)
    : 'TF';

  const formatCurrency = (val?: number, currency = 'USD') => {
    if (val === undefined || val === null) return null;
    return `${val.toLocaleString()} ${currency}`;
  };

  return (
    <header className="h-14 bg-surface border-b border-warm-200 px-4 sm:px-6 flex items-center justify-between shrink-0 z-30 sticky top-0">
      <div className="flex items-center gap-2.5 sm:gap-3 min-w-0">
        {onToggleMobileMenu && (
          <button
            type="button"
            onClick={onToggleMobileMenu}
            className="p-1.5 rounded-md lg:hidden text-ink-600 hover:text-ink-900 hover:bg-canvas-subtle"
            aria-label="Toggle Navigation Menu"
          >
            {mobileMenuOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
          </button>
        )}

        <div className="flex items-center gap-2 bg-canvas border border-warm-200 rounded-md px-2.5 py-1 max-w-[240px] sm:max-w-sm">
          <Briefcase className="w-3.5 h-3.5 text-burgundy-700 shrink-0" aria-hidden="true" />
          <label htmlFor="active-pursuit-select" className="hidden sm:inline text-xs text-ink-500 whitespace-nowrap">
            Workspace:
          </label>
          <select
            id="active-pursuit-select"
            value={activeTenderId || ''}
            onChange={(e) => onSelectTender(e.target.value)}
            className="bg-transparent text-xs font-semibold text-ink-900 focus:outline-none cursor-pointer max-w-[140px] sm:max-w-[230px] truncate pr-1"
          >
            {tenders.length === 0 && <option value="">No Active Tenders</option>}
            {tenders.map((t) => (
              <option key={t.id} value={t.id}>
                {t.reference_number ? `${t.reference_number} — ` : ''}
                {t.title}
              </option>
            ))}
          </select>
        </div>

        {activeTender?.estimated_value != null && (
          <span className="hidden md:inline-flex items-center px-2.5 py-1 rounded bg-canvas-muted border border-warm-200 text-ink-700 text-xs font-mono tabular-nums shrink-0">
            {formatCurrency(activeTender.estimated_value, activeTender.currency)}
          </span>
        )}
      </div>

      <div className="flex items-center gap-2.5 sm:gap-3 shrink-0">
        <div className="relative hidden md:block">
          <Search
            className="w-3.5 h-3.5 text-ink-400 absolute left-2.5 top-1/2 -translate-y-1/2 pointer-events-none"
            aria-hidden="true"
          />
          <input
            type="search"
            aria-label="Search tenders, clauses, and evidence"
            value={searchQuery}
            onChange={(e) => onSearchChange(e.target.value)}
            placeholder="Search tenders, clauses, evidence..."
            className="w-48 lg:w-64 pl-8 pr-3 py-1.5 bg-canvas border border-warm-200 hover:border-warm-300 focus:border-burgundy-700 rounded-md text-xs text-ink-900 placeholder-ink-400 focus:outline-none"
          />
        </div>

        <button
          type="button"
          onClick={() => onOpenNotifications?.()}
          className="relative p-2 rounded-md bg-canvas hover:bg-canvas-subtle border border-warm-200 text-ink-600 hover:text-ink-900"
          aria-label="Deadlines and notifications"
          title="Deadlines & Notifications"
        >
          <Bell className="w-4 h-4" />
          {unreadCount > 0 && (
            <span className="absolute -top-1 -right-1 min-w-[16px] h-4 px-1 rounded-full bg-burgundy-700 text-[10px] font-semibold text-white flex items-center justify-center">
              {unreadCount}
            </span>
          )}
        </button>

        <div className="relative">
          <button
            type="button"
            onClick={() => setProfileOpen(!profileOpen)}
            aria-expanded={profileOpen}
            aria-haspopup="menu"
            className="flex items-center gap-2 px-1.5 py-1 rounded-md hover:bg-canvas-subtle border border-transparent hover:border-warm-200"
          >
            <div className="w-7 h-7 rounded-md bg-burgundy-700 text-white flex items-center justify-center text-xs font-semibold">
              {initials}
            </div>
            <div className="hidden lg:block text-left">
              <div className="text-xs font-semibold text-ink-900 leading-tight">
                {user.full_name || 'User'}
              </div>
              <div className="text-[11px] text-ink-500 leading-tight">{user.role}</div>
            </div>
            <ChevronDown className="w-3.5 h-3.5 text-ink-400 hidden lg:block" aria-hidden="true" />
          </button>

          {profileOpen && (
            <div
              role="menu"
              className="absolute right-0 mt-1.5 w-64 bg-surface border border-warm-200 rounded-lg shadow-dropdown p-3.5 z-50"
            >
              <div className="pb-3 border-b border-warm-200 mb-2.5">
                <div className="font-semibold text-sm text-ink-900">{user.full_name}</div>
                <div className="text-xs text-ink-500 font-mono truncate">{user.email}</div>
                <div className="text-[11px] text-ink-700 mt-2 inline-flex items-center gap-1.5 bg-canvas-muted px-2 py-0.5 rounded border border-warm-200">
                  <UserCheck className="w-3.5 h-3.5 text-semantic-success" aria-hidden="true" />
                  <span>Role: {user.role}</span>
                </div>
              </div>

              {organizations.length > 0 && (
                <div className="mb-3">
                  <label
                    htmlFor="org-switcher-select"
                    className="text-[11px] font-semibold text-ink-500 uppercase tracking-wider mb-1 flex items-center gap-1"
                  >
                    <Building className="w-3 h-3" aria-hidden="true" />
                    Organization
                  </label>
                  <select
                    id="org-switcher-select"
                    value={selectedOrgId || organizations[0]?.id || ''}
                    onChange={(e) => onSelectOrg(e.target.value)}
                    className="w-full bg-canvas border border-warm-200 rounded-md text-xs text-ink-900 p-1.5 focus:outline-none focus:border-burgundy-700"
                  >
                    {organizations.map((org) => (
                      <option key={org.id} value={org.id}>
                        {org.name}
                      </option>
                    ))}
                  </select>
                </div>
              )}

              <button
                type="button"
                onClick={() => {
                  setProfileOpen(false);
                  onLogout();
                }}
                className="w-full flex items-center gap-2 px-2.5 py-1.5 rounded-md text-xs font-medium text-semantic-error hover:bg-semantic-error-bg border border-transparent hover:border-semantic-error-border"
              >
                <LogOut className="w-3.5 h-3.5" aria-hidden="true" />
                Sign Out
              </button>
            </div>
          )}
        </div>
      </div>
    </header>
  );
};
