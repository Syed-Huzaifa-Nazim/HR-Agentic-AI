import { describe, expect, it } from 'vitest';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { ClaimMap } from '../claims/ClaimMap';
import { ScoreRing } from '../ui/Glass';
import { ThemeProvider, ToastProvider } from '../../context/ToastContext';
import { HomePage } from '../../pages/public/PublicPages';
import type { ClaimItem } from '../../types/api';

describe('ClaimMap component', () => {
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

  it('renders landing page hero, interactive claim preview toggle, ScoreRing, and FAQ safely', async () => {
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
    expect(screen.getByText(/Frequently Asked Questions/i)).toBeInTheDocument();
    expect(screen.getByText('86')).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: /Thin Claims/i }));
    await waitFor(() => {
      expect(screen.getByText(/Managed Kubernetes clusters/i)).toBeInTheDocument();
    });
  });
});
