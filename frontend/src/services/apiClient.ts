import axios, { AxiosError, InternalAxiosRequestConfig } from 'axios';
import { isDevAuthEnabled, supabase } from './supabaseClient';
import type { ApiErrorEnvelope } from '../types/api';

const API_BASE = (import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000').replace(/\/$/, '');

let devAccessToken: string | null = localStorage.getItem('dev_access_token');
let coldStartListener: ((waking: boolean) => void) | null = null;

export function setDevAccessToken(token: string | null): void {
  devAccessToken = token;
  if (token) {
    localStorage.setItem('dev_access_token', token);
  } else {
    localStorage.removeItem('dev_access_token');
  }
}

export function getDevAccessToken(): string | null {
  return devAccessToken;
}

export function onColdStartChange(fn: ((waking: boolean) => void) | null): void {
  coldStartListener = fn;
}

export class NormalizedApiError extends Error {
  code: string;
  status: number;
  details?: Record<string, unknown>;

  constructor(message: string, code: string, status: number, details?: Record<string, unknown>) {
    super(message);
    this.code = code;
    this.status = status;
    this.details = details;
  }
}

export const apiClient = axios.create({
  baseURL: API_BASE,
  timeout: 15000,
});

async function getBearerToken(): Promise<string | null> {
  if (isDevAuthEnabled && devAccessToken) {
    return devAccessToken;
  }
  const { data } = await supabase.auth.getSession();
  return data.session?.access_token ?? devAccessToken ?? null;
}

apiClient.interceptors.request.use(async (config: InternalAxiosRequestConfig) => {
  const isPortal = config.url?.startsWith('/api/portal');
  if (!isPortal) {
    const token = await getBearerToken();
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
  }
  const activeCompany = localStorage.getItem('active_company_id');
  if (activeCompany && !isPortal) {
    config.headers['X-Company-Id'] = activeCompany;
  }
  return config;
});

apiClient.interceptors.response.use(
  (response) => {
    coldStartListener?.(false);
    return response;
  },
  async (error: AxiosError<ApiErrorEnvelope>) => {
    const original = error.config as (InternalAxiosRequestConfig & { _retry?: boolean; _coldRetry?: boolean }) | undefined;

    // Cold-start detection & automatic retry on network/timeout errors
    if (original && !original._coldRetry && (!error.response || error.code === 'ECONNABORTED')) {
      original._coldRetry = true;
      coldStartListener?.(true);
      await new Promise((r) => setTimeout(r, 1200));
      try {
        const res = await apiClient(original);
        coldStartListener?.(false);
        return res;
      } catch (e) {
        coldStartListener?.(false);
        return Promise.reject(e);
      }
    }

    // Refresh Supabase session once on 401
    if (error.response?.status === 401 && original && !original._retry && !isDevAuthEnabled) {
      original._retry = true;
      const { data } = await supabase.auth.refreshSession();
      if (data.session?.access_token) {
        original.headers.Authorization = `Bearer ${data.session.access_token}`;
        return apiClient(original);
      }
    }

    const env = error.response?.data?.error;
    const code = env?.code || (error.response?.status === 429 ? 'RATE_LIMITED' : 'NETWORK_ERROR');
    const message = env?.message || error.message || 'Request failed';
    const status = error.response?.status || 0;
    return Promise.reject(new NormalizedApiError(message, code, status, env?.details));
  }
);
