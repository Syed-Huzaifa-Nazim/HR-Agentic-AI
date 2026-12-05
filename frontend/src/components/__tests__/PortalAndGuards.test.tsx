import { describe, expect, it, vi } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { ThemeProvider, ToastProvider } from '../../context/ToastContext';
import { PortalPage } from '../../pages/portal/PortalPages';
import { portalService } from '../../services/interviewService';

describe('PortalPage consent & error UX', () => {
  it('renders AI disclosure and consent gate before starting', async () => {
    vi.spyOn(portalService, 'getInfo').mockResolvedValueOnce({
      company_name: 'Acme Labs',
      job_title: 'Senior Backend Engineer',
      candidate_first_name: 'Alex',
      duration_min: 15,
      estimated_questions: 8,
      status: 'ready',
      requires_consent: true,
      ai_disclosure_text: 'This interview is conducted by an AI assistant on behalf of Acme Labs.',
    });

    render(
      <MemoryRouter initialEntries={['/interview/test-token-123']}>
        <ThemeProvider>
          <ToastProvider>
            <Routes>
              <Route path="/interview/:token" element={<PortalPage />} />
            </Routes>
          </ToastProvider>
        </ThemeProvider>
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText(/AI Screening Disclosure & Consent/i)).toBeInTheDocument();
    });
    expect(screen.getByText(/You're speaking with an AI interviewer/i)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /I Understand & Consent/i })).toBeInTheDocument();
  });

  it('renders friendly unavailable screen on expired/invalid link', async () => {
    vi.spyOn(portalService, 'getInfo').mockRejectedValueOnce(new Error('This interview link has expired'));

    render(
      <MemoryRouter initialEntries={['/interview/expired-token']}>
        <ThemeProvider>
          <ToastProvider>
            <Routes>
              <Route path="/interview/:token" element={<PortalPage />} />
            </Routes>
          </ToastProvider>
        </ThemeProvider>
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText(/Interview Link Unavailable/i)).toBeInTheDocument();
    });
    expect(screen.getByText(/This interview link has expired/i)).toBeInTheDocument();
  });
});
