import { apiClient } from './apiClient';
import type { CandidateDetail, CandidateListItem, JobPosition } from '../types/api';

export const candidateService = {
  async list(params?: { q?: string; status?: string; page?: number }) {
    const { data } = await apiClient.get<{ items: CandidateListItem[]; total: number }>('/api/candidates', { params });
    return data;
  },
  async create(payload: { full_name: string; email?: string; phone?: string }) {
    const { data } = await apiClient.post('/api/candidates', payload);
    return data;
  },
  async get(id: string) {
    const { data } = await apiClient.get<CandidateDetail>(`/api/candidates/${id}`);
    return data;
  },
  async remove(id: string, hard = false) {
    await apiClient.delete(`/api/candidates/${id}`, { params: { hard } });
  },
  async uploadResume(candidateId: string, file: File, onProgress?: (pct: number) => void) {
    const form = new FormData();
    form.append('candidate_id', candidateId);
    form.append('file', file);
    const { data } = await apiClient.post<{ resume_id: string; parse_status: string }>('/api/resumes/upload', form, {
      headers: { 'Content-Type': 'multipart/form-data' },
      onUploadProgress: (evt) => {
        if (evt.total && onProgress) {
          onProgress(Math.round((evt.loaded / evt.total) * 100));
        }
      },
    });
    return data;
  },
  async getResumeStatus(resumeId: string) {
    const { data } = await apiClient.get<{ resume_id: string; parse_status: string; step: number; error?: string }>(`/api/resumes/${resumeId}/status`);
    return data;
  },
  async getResumeDownloadUrl(resumeId: string) {
    const { data } = await apiClient.get<{ url: string; expires_in: number }>(`/api/resumes/${resumeId}/download-url`);
    return data;
  },
  async reprocessResume(resumeId: string) {
    const { data } = await apiClient.post(`/api/resumes/${resumeId}/reprocess`);
    return data;
  },
};

export const jobService = {
  async list(params?: { status?: string; page?: number }) {
    const { data } = await apiClient.get<{ items: JobPosition[]; total: number }>('/api/jobs', { params });
    return data;
  },
  async create(payload: { title: string; description: string; required_skills: string[]; difficulty: string }) {
    const { data } = await apiClient.post<JobPosition>('/api/jobs', payload);
    return data;
  },
  async get(id: string) {
    const { data } = await apiClient.get<JobPosition>(`/api/jobs/${id}`);
    return data;
  },
  async analyze(id: string) {
    const { data } = await apiClient.post(`/api/jobs/${id}/analyze`);
    return data;
  },
  async remove(id: string) {
    await apiClient.delete(`/api/jobs/${id}`);
  },
};
