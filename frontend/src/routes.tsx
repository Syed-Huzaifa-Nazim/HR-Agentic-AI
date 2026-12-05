import React from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { useAuth } from './context/AuthContext';
import {
  AboutPage,
  ContactPage,
  FeaturesPage,
  HomePage,
  HowItWorksPage,
  LegalPage,
  PricingPage,
} from './pages/public/PublicPages';
import {
  CompleteRegistrationPage,
  ForgotPasswordPage,
  LoginPage,
  ResetPasswordPage,
  SignUpPage,
} from './pages/auth/AuthPages';
import { DashboardPage } from './pages/app/Dashboard';
import { JobsPage } from './pages/app/Jobs';
import { CandidatesPage } from './pages/app/Candidates';
import { CandidateDetailPage } from './pages/app/CandidateDetail';
import { InterviewsPage } from './pages/app/Interviews';
import { InterviewSetupPage } from './pages/app/InterviewSetup';
import { InterviewMonitorPage } from './pages/app/InterviewMonitor';
import { ReportPage } from './pages/app/Report';
import { ComparePage } from './pages/app/Compare';
import { SettingsPage } from './pages/app/Settings';
import { PortalPage } from './pages/portal/PortalPages';
import {
  AdminActivityPage,
  AdminAiUsagePage,
  AdminAnalyticsPage,
  AdminCompaniesPage,
  AdminOverviewPage,
  AdminSettingsPage,
  AdminSystemHealthPage,
  AdminUsersPage,
} from './pages/admin/AdminPages';

const RequireAuth: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { me, loading } = useAuth();
  if (loading) return <div className="p-8 text-center text-sm text-muted">Loading session…</div>;
  if (!me) return <Navigate to="/login" replace />;
  if (me.memberships.length === 0) return <Navigate to="/complete-registration" replace />;
  return <>{children}</>;
};

const RequireAdmin: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { me, loading } = useAuth();
  if (loading) return <div className="p-8 text-center text-sm text-muted">Loading session…</div>;
  if (!me) return <Navigate to="/login" replace />;
  if (me.platform_role !== 'platform_admin') return <Navigate to="/app/dashboard" replace />;
  return <>{children}</>;
};

export const AppRoutes: React.FC = () => (
  <BrowserRouter>
    <Routes>
      {/* Public */}
      <Route path="/" element={<HomePage />} />
      <Route path="/about" element={<AboutPage />} />
      <Route path="/features" element={<FeaturesPage />} />
      <Route path="/how-it-works" element={<HowItWorksPage />} />
      <Route path="/pricing" element={<PricingPage />} />
      <Route path="/contact" element={<ContactPage />} />
      <Route path="/privacy" element={<LegalPage kind="privacy" />} />
      <Route path="/terms" element={<LegalPage kind="terms" />} />

      {/* Auth */}
      <Route path="/login" element={<LoginPage />} />
      <Route path="/signup" element={<SignUpPage />} />
      <Route path="/forgot-password" element={<ForgotPasswordPage />} />
      <Route path="/reset-password" element={<ResetPasswordPage />} />
      <Route path="/complete-registration" element={<CompleteRegistrationPage />} />

      {/* Candidate Portal (token-scoped, no account) */}
      <Route path="/interview/:token" element={<PortalPage />} />

      {/* Recruiter App */}
      <Route path="/app/dashboard" element={<RequireAuth><DashboardPage /></RequireAuth>} />
      <Route path="/app/jobs" element={<RequireAuth><JobsPage /></RequireAuth>} />
      <Route path="/app/candidates" element={<RequireAuth><CandidatesPage /></RequireAuth>} />
      <Route path="/app/candidates/:id" element={<RequireAuth><CandidateDetailPage /></RequireAuth>} />
      <Route path="/app/interviews" element={<RequireAuth><InterviewsPage /></RequireAuth>} />
      <Route path="/app/interviews/new" element={<RequireAuth><InterviewSetupPage /></RequireAuth>} />
      <Route path="/app/interviews/:id" element={<RequireAuth><InterviewMonitorPage /></RequireAuth>} />
      <Route path="/app/reports/:interviewId" element={<RequireAuth><ReportPage /></RequireAuth>} />
      <Route path="/app/compare" element={<RequireAuth><ComparePage /></RequireAuth>} />
      <Route path="/app/settings/company" element={<RequireAuth><SettingsPage /></RequireAuth>} />
      <Route path="/app/settings/usage" element={<RequireAuth><SettingsPage /></RequireAuth>} />

      {/* Platform Admin */}
      <Route path="/admin" element={<RequireAdmin><AdminOverviewPage /></RequireAdmin>} />
      <Route path="/admin/companies" element={<RequireAdmin><AdminCompaniesPage /></RequireAdmin>} />
      <Route path="/admin/users" element={<RequireAdmin><AdminUsersPage /></RequireAdmin>} />
      <Route path="/admin/analytics" element={<RequireAdmin><AdminAnalyticsPage /></RequireAdmin>} />
      <Route path="/admin/ai-usage" element={<RequireAdmin><AdminAiUsagePage /></RequireAdmin>} />
      <Route path="/admin/system" element={<RequireAdmin><AdminSystemHealthPage /></RequireAdmin>} />
      <Route path="/admin/settings" element={<RequireAdmin><AdminSettingsPage /></RequireAdmin>} />
      <Route path="/admin/activity" element={<RequireAdmin><AdminActivityPage /></RequireAdmin>} />

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  </BrowserRouter>
);
