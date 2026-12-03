import React, { act } from 'react';
import { createRoot, Root } from 'react-dom/client';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { PortfolioIntelligenceView } from './PortfolioIntelligenceView';
import { EnterpriseIntegrationsView } from './EnterpriseIntegrationsView';
import { GovernanceAdminView } from './GovernanceAdminView';
import { OperationalReadinessView } from './OperationalReadinessView';

(globalThis as Record<string, unknown>).IS_REACT_ACT_ENVIRONMENT = true;

describe('Phases 15-19 Interactive DOM & API Workflows', () => {
  let container: HTMLDivElement;
  let root: Root;

  beforeEach(() => {
    container = document.createElement('div');
    document.body.appendChild(container);
    root = createRoot(container);
  });

  afterEach(async () => {
    await act(async () => {
      root.unmount();
    });
    container.remove();
    vi.restoreAllMocks();
  });

  it('PortfolioIntelligenceView fetches and filters portfolio metrics', async () => {
    const fetchMock = vi.fn().mockImplementation(async (url: string) => {
      if (url.includes('/portfolio/organization/intelligence')) {
        return new Response(
          JSON.stringify({
            total_tenders: 4,
            active_bids_count: 2,
            outcomes: { win_rate_percentage: 50.0, won: 1, eligible_decided: 2, verified_official: 1, unverified: 1 },
            pipeline_value_by_currency: { USD: '350000.00' },
            readiness_and_exposure: { open_human_tasks: 1, unacknowledged_critical_amendments: 0 },
            forecasting: { disclosure: 'Historical descriptive conversion rate across 2 decided bids.' },
          }),
          { status: 200, headers: { 'Content-Type': 'application/json' } }
        );
      }
      return new Response(
        JSON.stringify({ deadline_conflicts: [], concentration_warnings: ['Buyer concentration: 2/2'], prioritized_bids: [] }),
        { status: 200, headers: { 'Content-Type': 'application/json' } }
      );
    });
    vi.stubGlobal('fetch', fetchMock);

    await act(async () => {
      root.render(React.createElement(PortfolioIntelligenceView, { organizationId: 'org-1' }));
    });
    await act(async () => {
      await Promise.resolve();
    });

    expect(container.textContent).toContain('4 / 2');
    expect(container.textContent).toContain('50% (N=2)');
    expect(container.textContent).toContain('Buyer concentration: 2/2');

    const catInput = container.querySelector('input[placeholder="Filter by category"]') as HTMLInputElement;
    expect(catInput).toBeTruthy();
    await act(async () => {
      const setter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value')?.set;
      setter?.call(catInput, 'IT');
      catInput.dispatchEvent(new Event('change', { bubbles: true }));
    });
    await act(async () => {
      await Promise.resolve();
    });
    expect(fetchMock).toHaveBeenCalledWith(expect.stringContaining('category=IT'), expect.anything());
  });

  it('EnterpriseIntegrationsView creates API key (one-time secret) and displays webhook status', async () => {
    const fetchMock = vi.fn().mockImplementation(async (url: string, init?: RequestInit) => {
      if (url.includes('/enterprise-integrations/api-keys') && init?.method === 'POST') {
        return new Response(
          JSON.stringify({ id: 'key-1', secret_once: 'tf_live_secret_once_123' }),
          { status: 201, headers: { 'Content-Type': 'application/json' } }
        );
      }
      if (url.includes('/enterprise-integrations/api-keys')) {
        return new Response(JSON.stringify({ api_keys: [{ id: 'k-0', name: 'ERP Key', key_prefix: 'tf_live_abc', status: 'active' }] }), {
          status: 200,
          headers: { 'Content-Type': 'application/json' },
        });
      }
      if (url.includes('/enterprise-integrations/webhooks')) {
        return new Response(
          JSON.stringify({
            webhooks: [{ id: 'wh-1', target_url: 'https://erp.example.com/hook', is_active: true, event_types: ['bid.approved'] }],
          }),
          { status: 200, headers: { 'Content-Type': 'application/json' } }
        );
      }
      return new Response(JSON.stringify({ integrations: [{ id: 'int-1', name: 'SAP ERP', category: 'erp', health_status: 'healthy' }] }), {
        status: 200,
        headers: { 'Content-Type': 'application/json' },
      });
    });
    vi.stubGlobal('fetch', fetchMock);

    await act(async () => {
      root.render(React.createElement(EnterpriseIntegrationsView, { organizationId: 'org-1' }));
    });
    await act(async () => {
      await Promise.resolve();
    });

    expect(container.textContent).toContain('SAP ERP');
    expect(container.textContent).toContain('https://erp.example.com/hook');
    const createKeyBtn = Array.from(container.querySelectorAll('button')).find((b) => b.textContent?.includes('Issue API Key'));
    expect(createKeyBtn).toBeTruthy();
    await act(async () => {
      createKeyBtn?.click();
    });
    await act(async () => {
      await Promise.resolve();
    });
    expect(container.textContent).toContain('tf_live_secret_once_123');
  });

  it('GovernanceAdminView renders policies, legal holds, and audit hash-chain verification', async () => {
    const fetchMock = vi.fn().mockImplementation(async (url: string) => {
      if (url.includes('/governance/audit-events')) {
        return new Response(
          JSON.stringify({ chain_verification: { valid: true, checked_events: 5 }, events: [] }),
          { status: 200, headers: { 'Content-Type': 'application/json' } }
        );
      }
      if (url.includes('/governance/policies')) {
        return new Response(
          JSON.stringify({ policies: [{ id: 'p-1', policy_name: 'segregation_of_duties', version_number: 1, is_active: true }] }),
          { status: 200, headers: { 'Content-Type': 'application/json' } }
        );
      }
      if (url.includes('/governance/legal-holds')) {
        return new Response(
          JSON.stringify({ legal_holds: [{ id: 'hold-1', resource_type: 'tender', resource_id: 't-1', is_active: true }] }),
          { status: 200, headers: { 'Content-Type': 'application/json' } }
        );
      }
      return new Response(JSON.stringify({ controls: [] }), { status: 200, headers: { 'Content-Type': 'application/json' } });
    });
    vi.stubGlobal('fetch', fetchMock);

    await act(async () => {
      root.render(React.createElement(GovernanceAdminView, { organizationId: 'org-1' }));
    });
    await act(async () => {
      await Promise.resolve();
    });

    expect(container.textContent).toContain('segregation_of_duties');
    expect(container.textContent).toContain('VALID (5 events)');
    expect(container.textContent).toContain('tender: t-1');
  });

  it('OperationalReadinessView loads summary, preflight, and runs backup verification', async () => {
    const fetchMock = vi.fn().mockImplementation(async (url: string, init?: RequestInit) => {
      if (url.includes('/operations/backups/verify') && init?.method === 'POST') {
        return new Response(
          JSON.stringify({ backup: { id: 'bkp-1', restore_verified: true, checksum_sha256: 'abcdef1234567890' } }),
          { status: 201, headers: { 'Content-Type': 'application/json' } }
        );
      }
      if (url.includes('/operations/summary')) {
        return new Response(
          JSON.stringify({
            jobs: { queued_or_running: 1, failed: 0 },
            connectors: { failed_runs: 0 },
            webhooks: { dead_letter: 2 },
            environment: 'test',
            app_version: '1.0.0',
          }),
          { status: 200, headers: { 'Content-Type': 'application/json' } }
        );
      }
      return new Response(
        JSON.stringify({
          ready_for_release: true,
          checks: [{ check: 'database_connectivity', severity: 'blocker', passed: true }],
        }),
        { status: 200, headers: { 'Content-Type': 'application/json' } }
      );
    });
    vi.stubGlobal('fetch', fetchMock);

    await act(async () => {
      root.render(React.createElement(OperationalReadinessView, { organizationId: 'org-1' }));
    });
    await act(async () => {
      await Promise.resolve();
    });

    expect(container.textContent).toContain('database_connectivity');
    expect(container.textContent).toContain('PASS');

    const verifyBtn = Array.from(container.querySelectorAll('button')).find((b) => b.textContent?.includes('Verify Backup Restore'));
    await act(async () => {
      verifyBtn?.click();
    });
    await act(async () => {
      await Promise.resolve();
    });
    expect(container.textContent).toContain('verified=true');
  });
});
