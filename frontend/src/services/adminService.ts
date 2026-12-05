import { apiClient } from './apiClient';

export const adminService = {
  async dashboard() {
    const { data } = await apiClient.get('/api/admin/dashboard');
    return data;
  },
  async companies(params?: { q?: string; status?: string; page?: number }) {
    const { data } = await apiClient.get('/api/admin/companies', { params });
    return data;
  },
  async companyDetail(id: string) {
    const { data } = await apiClient.get(`/api/admin/companies/${id}`);
    return data;
  },
  async setCompanyStatus(id: string, status: 'active' | 'suspended', reason: string) {
    const { data } = await apiClient.patch(`/api/admin/companies/${id}/status`, { status, reason });
    return data;
  },
  async users(params?: { q?: string; status?: string; page?: number }) {
    const { data } = await apiClient.get('/api/admin/users', { params });
    return data;
  },
  async setUserStatus(id: string, status: 'active' | 'suspended', reason: string) {
    const { data } = await apiClient.patch(`/api/admin/users/${id}/status`, { status, reason });
    return data;
  },
  async analytics(days = 30) {
    const { data } = await apiClient.get('/api/admin/analytics', { params: { days } });
    return data;
  },
  async tokenUsage(days = 30) {
    const { data } = await apiClient.get('/api/admin/token-usage', { params: { days } });
    return data;
  },
  async aiErrors() {
    const { data } = await apiClient.get('/api/admin/ai-errors');
    return data;
  },
  async systemHealth() {
    const { data } = await apiClient.get('/api/admin/system-health');
    return data;
  },
  async settings() {
    const { data } = await apiClient.get('/api/admin/settings');
    return data;
  },
  async updateSettings(payload: Record<string, unknown>) {
    const { data } = await apiClient.patch('/api/admin/settings', payload);
    return data;
  },
  async activity(params?: { action?: string; page?: number }) {
    const { data } = await apiClient.get('/api/admin/activity', { params });
    return data;
  },
};

export const companySettingsService = {
  async me() {
    const { data } = await apiClient.get('/api/companies/me');
    return data;
  },
  async updateName(name: string) {
    const { data } = await apiClient.patch('/api/companies/me', { name });
    return data;
  },
  async usage(days = 30) {
    const { data } = await apiClient.get('/api/companies/me/usage', { params: { days } });
    return data;
  },
  async team() {
    const { data } = await apiClient.get('/api/team');
    return data;
  },
  async invite(email: string, role: 'hr_manager' | 'recruiter') {
    const { data } = await apiClient.post('/api/team/invite', { email, role });
    return data;
  },
  async updateMember(id: string, payload: { role?: string; status?: string }) {
    const { data } = await apiClient.patch(`/api/team/${id}`, payload);
    return data;
  },
};
