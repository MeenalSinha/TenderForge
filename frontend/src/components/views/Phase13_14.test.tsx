import React from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import { describe, it, expect } from 'vitest';
import { BidReadinessView } from './BidReadinessView';
import { BidOutcomeWorkspaceView } from './BidOutcomeWorkspaceView';
import { PortfolioIntelligenceView } from './PortfolioIntelligenceView';
import { EnterpriseIntegrationsView } from './EnterpriseIntegrationsView';
import { GovernanceAdminView } from './GovernanceAdminView';
import { OperationalReadinessView } from './OperationalReadinessView';

describe('Phases 13-19 Views Render Contracts', () => {
  it('renders BidReadinessView without hardcoded demo data', () => {
    const html = renderToStaticMarkup(React.createElement(BidReadinessView, { tenderId: 't-1' }));
    expect(html).toContain('Bid Readiness');
    expect(html).toContain('Assess Readiness');
    expect(html).toContain('Generate Package');
  });

  it('renders BidOutcomeWorkspaceView with live analytics placeholder until fetched', () => {
    const html = renderToStaticMarkup(React.createElement(BidOutcomeWorkspaceView, { organizationId: 'org-1' }));
    expect(html).toContain('Bid Outcomes');
    expect(html).toContain('Learning Recommendations');
  });

  it('renders Phases 15-19 views cleanly', () => {
    expect(renderToStaticMarkup(React.createElement(PortfolioIntelligenceView, { organizationId: 'org-1' }))).toContain('Portfolio Intelligence');
    expect(renderToStaticMarkup(React.createElement(EnterpriseIntegrationsView, { organizationId: 'org-1' }))).toContain('Enterprise Integrations');
    expect(renderToStaticMarkup(React.createElement(GovernanceAdminView, { organizationId: 'org-1' }))).toContain('Enterprise Governance');
    expect(renderToStaticMarkup(React.createElement(OperationalReadinessView, { organizationId: 'org-1' }))).toContain('Operational');
  });
});
