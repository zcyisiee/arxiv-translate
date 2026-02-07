import type {
  CheckTranslationResponse,
  StartTranslationRequest,
  StartTranslationResponse,
  TaskStatusResponse,
} from '@/types';

export type { CheckTranslationResponse } from '@/types';

export const API_BASE = '/api';

export async function fetcher<T = unknown>(
  url: string, 
  options?: RequestInit
): Promise<T> {
  const res = await fetch(`${API_BASE}${url}`, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      ...options?.headers,
    },
  });

  if (!res.ok) {
    const text = await res.text();
    throw new Error(text || `API Error: ${res.status} ${res.statusText}`);
  }

  return res.json();
}

export const api = {
  get: <T>(url: string) => fetcher<T>(url),
  post: <T>(url: string, body: unknown) => fetcher<T>(url, {
    method: 'POST',
    body: JSON.stringify(body),
  }),
};

export const translateApi = {
  checkTranslation: (arxivUrl: string) =>
    api.get<CheckTranslationResponse>(`/translate/check?arxiv_url=${encodeURIComponent(arxivUrl)}`),

  startTranslation: (request: StartTranslationRequest) =>
    api.post<StartTranslationResponse>('/translate', request),

  getTaskStatus: (taskId: string) =>
    api.get<TaskStatusResponse>(`/translate/${taskId}`),
};
