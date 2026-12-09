import { apiClient, setDevAccessToken } from './apiClient';
import { isDevAuthEnabled, supabase } from './supabaseClient';
import type { AuthMeResponse } from '../types/api';

export interface PendingInvite {
  company_id: string;
  company_name: string;
  role: 'hr_manager' | 'recruiter';
}

export const authService = {
  async me(): Promise<AuthMeResponse> {
    const { data } = await apiClient.get<AuthMeResponse>('/api/auth/me');
    return data;
  },

  /** Create a new company (companyName) or join an invited one (inviteCompanyId). */
  async completeRegistration(companyName?: string, inviteCompanyId?: string) {
    const { data } = await apiClient.post('/api/auth/complete-registration', {
      ...(companyName ? { company_name: companyName } : {}),
      ...(inviteCompanyId ? { invite_company_id: inviteCompanyId } : {}),
    });
    return data;
  },

  async pendingInvites(): Promise<PendingInvite[]> {
    const { data } = await apiClient.get<{ items: PendingInvite[] }>('/api/auth/invites');
    return data.items;
  },

  async devLogin(email: string, fullName: string, platformRole: 'user' | 'platform_admin' = 'user') {
    const { data } = await apiClient.post<{ access_token: string; me: AuthMeResponse }>('/api/auth/dev-login', {
      email,
      full_name: fullName,
      platform_role: platformRole,
    });
    setDevAccessToken(data.access_token);
    return data.me;
  },

  async signOut() {
    try {
      await apiClient.post('/api/auth/logout');
    } catch {
      // ignore if already unauthenticated
    }
    setDevAccessToken(null);
    localStorage.removeItem('active_company_id');
    if (!isDevAuthEnabled) {
      await supabase.auth.signOut();
    }
  },
};
