import { apiClient } from './apiClient';
import type { ClaimItem, DashboardSummary, InterviewReportDTO, InterviewSummaryItem } from '../types/api';

export const interviewService = {
  async dashboard() {
    const { data } = await apiClient.get<DashboardSummary>('/api/dashboard/summary');
    return data;
  },
  async list(params?: { status?: string; job_id?: string; page?: number }) {
    const { data } = await apiClient.get<{ items: InterviewSummaryItem[]; total: number }>('/api/interviews', { params });
    return data;
  },
  async create(payload: {
    candidate_id: string;
    resume_id: string;
    job_id: string;
    config: {
      duration_min: number;
      num_questions: number;
      difficulty: 'junior' | 'mid' | 'senior';
      language: 'en' | 'roman_urdu' | 'urdu';
      type_mix: 'mixed' | 'technical' | 'behavioral';
      link_expiry_days: number;
    };
  }) {
    const { data } = await apiClient.post<{ interview_id: string; status: string }>('/api/interviews', payload);
    return data;
  },
  async get(id: string) {
    const { data } = await apiClient.get(`/api/interviews/${id}`);
    return data;
  },
  async issueLink(id: string, expiryDays?: number) {
    const { data } = await apiClient.post<{ url: string; token: string; expires_at: string }>(`/api/interviews/${id}/link`, {
      expiry_days: expiryDays,
    });
    return data;
  },
  async getClaims(id: string) {
    const { data } = await apiClient.get<{ interview_status: string; claims: ClaimItem[]; updated_at: string }>(`/api/interviews/${id}/claims`);
    return data;
  },
  async cancel(id: string) {
    await apiClient.post(`/api/interviews/${id}/cancel`);
  },
  async decide(id: string, decision: 'advance' | 'hold' | 'decline', notes?: string) {
    const { data } = await apiClient.patch(`/api/interviews/${id}/decision`, {
      recruiter_decision: decision,
      recruiter_notes: notes,
    });
    return data;
  },
  async compare(interviewIds: string[]) {
    const { data } = await apiClient.post('/api/interviews/compare', { interview_ids: interviewIds });
    return data;
  },
  async getReport(interviewId: string) {
    const { data } = await apiClient.get<InterviewReportDTO>(`/api/reports/${interviewId}`);
    return data;
  },
  async regenerateReport(interviewId: string) {
    const { data } = await apiClient.post(`/api/reports/${interviewId}/regenerate`);
    return data;
  },
  async getNotifications() {
    const { data } = await apiClient.get<{ unread_count: number; items: any[] }>('/api/notifications');
    return data;
  },
  async markNotificationRead(id: string) {
    await apiClient.post(`/api/notifications/${id}/read`);
  },
  async markAllNotificationsRead() {
    await apiClient.post('/api/notifications/read-all');
  },
};

export const portalService = {
  async getInfo(token: string) {
    const { data } = await apiClient.get(`/api/portal/interview/${token}`);
    return data;
  },
  async consent(token: string) {
    const { data } = await apiClient.post(`/api/portal/interview/${token}/consent`, { accepted: true });
    return data;
  },
  async start(token: string) {
    const { data } = await apiClient.post(`/api/portal/interview/${token}/start`);
    return data;
  },
  async state(token: string) {
    const { data } = await apiClient.get(`/api/portal/interview/${token}/state`);
    return data;
  },
  async answer(token: string, questionId: string, answer: string, clientMessageId: string) {
    const { data } = await apiClient.post(`/api/portal/interview/${token}/answer`, {
      question_id: questionId,
      answer,
      client_message_id: clientMessageId,
    });
    return data;
  },
  async endEarly(token: string, reason?: string) {
    const { data } = await apiClient.post(`/api/portal/interview/${token}/end`, { reason });
    return data;
  },
  async requestDeletion(token: string, message?: string) {
    const { data } = await apiClient.post(`/api/portal/interview/${token}/deletion-request`, { message });
    return data;
  },
};
