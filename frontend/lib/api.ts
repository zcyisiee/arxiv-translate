export const API_BASE = '/api';

export async function fetcher<T = any>(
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
    throw new Error(`API Error: ${res.status} ${res.statusText}`);
  }

  return res.json();
}

export const api = {
  get: <T>(url: string) => fetcher<T>(url),
  post: <T>(url: string, body: any) => fetcher<T>(url, {
    method: 'POST',
    body: JSON.stringify(body),
  }),
};
