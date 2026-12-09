import { describe, expect, it } from 'vitest';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { ClaimMap } from '../claims/ClaimMap';
import { ScoreRing } from '../ui/Glass';
import { ThemeProvider, ToastProvider } from '../../context/ToastContext';
import { FeaturesPage, HomePage, HowItWorksPage, PricingPage } from '../../pages/public/PublicPages';
import type { ClaimItem } from '../../types/api';

describe('ClaimMap & Public Pages', () => {
  it('renders all four claim states and expands evidence trail', () => {
    const claims: ClaimItem[] = [
      {
        id: '1',
        key: 'c1',
        statement: 'Migrated billing to AWS ECS',
        category: 'metric',
        status: 'VERIFIED',
        display_status: 'VERIFIED',
        reason: 'Concrete tools and 30% metric provided',
        evidence: [
          {
            id: 'e1',
            quote: 'I led the ECS Fargate migration using Terraform',
            effect: 'supports',
            signals: ['named_tools', 'own_role_stated'],
            explanation: 'Verified personal ownership',
          },
        ],
      },
      {
        id: '2',
        key: 'c2',
        statement: 'Served 10M ML predictions/day',
        category: 'metric',
        status: 'CONTRADICTION',
        display_status: 'Needs clarification — inconsistent with resume',
        reason: 'Timeline mismatch after clarification',
        evidence: [],
      },
      {
        id: '3',
        key: 'c3',
        statement: 'Expert in Kubernetes',
        status: 'WEAK',
        display_status: 'WEAK',
        evidence: [],
      },
      {
        id: '4',
        key: 'c4',
        statement: 'Built GraphQL gateway',
        status: 'UNVERIFIED',
        display_status: 'UNVERIFIED',
        evidence: [],
      },
    ];

    render(<ClaimMap claims={claims} />);

    expect(screen.getByText('VERIFIED')).toBeInTheDocument();
    expect(screen.getByText('Needs clarification — inconsistent with resume')).toBeInTheDocument();
    expect(screen.getByText('WEAK')).toBeInTheDocument();
    expect(screen.getByText('UNVERIFIED')).toBeInTheDocument();

    const toggleBtn = screen.getByText(/View evidence trail/i);
    fireEvent.click(toggleBtn);
    expect(screen.getByText('Verified personal ownership')).toBeInTheDocument();
  });

  it('renders landing page hero, workflow, features, interactive FAQ, and score ring', async () => {
    render(
      <MemoryRouter>
        <ThemeProvider>
          <ToastProvider>
            <HomePage />
            <ScoreRing score={86} />
          </ToastProvider>
        </ThemeProvider>
      </MemoryRouter>
    );
    expect(screen.getByText(/Verify resume claims with/i)).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: /How It Works in 4 Steps/i })).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: /Built for Trust & Auditability/i })).toBeInTheDocument();
    expect(screen.getByText('Deterministic Claim Rules')).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: /Frequently Asked Questions/i })).toBeInTheDocument();
    expect(screen.getByText('86')).toBeInTheDocument();

    // First FAQ is open by default.
    expect(screen.getAllByText(/Human recruiters make every hiring decision/i).length).toBeGreaterThan(0);

    // Opening another FAQ reveals its answer.
    fireEvent.click(screen.getByRole('button', { name: /What is the Claim Verification Map\?/i }));
    await waitFor(() => {
      expect(screen.getAllByText(/always backed by verbatim quotes/i).length).toBeGreaterThan(0);
    });
  });

  it('renders Features, HowItWorks, and Pricing pages', () => {
    const wrap = (ui: React.ReactNode) => (
      <MemoryRouter>
        <ThemeProvider>
          <ToastProvider>{ui}</ToastProvider>
        </ThemeProvider>
      </MemoryRouter>
    );
    const { rerender } = render(wrap(<FeaturesPage />));
    expect(screen.getByRole('heading', { name: /Platform Features/i })).toBeInTheDocument();
    expect(screen.getByText('Token Management')).toBeInTheDocument();

    rerender(wrap(<HowItWorksPage />));
    expect(screen.getByRole('heading', { name: /How ClaimVerify AI Works/i })).toBeInTheDocument();
    expect(screen.getByText(/Parse Once:/i)).toBeInTheDocument();

    rerender(wrap(<PricingPage />));
    expect(screen.getByRole('heading', { name: /Simple, Transparent Plans/i })).toBeInTheDocument();
    expect(screen.getByText('Free MVP')).toBeInTheDocument();
  });
});
