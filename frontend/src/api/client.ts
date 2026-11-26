import type { ApiDetail } from './types';

export class ApiError extends Error {
  constructor(message: string, public readonly status: number) { super(message); this.name = 'ApiError'; }
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers);
  if (init.body && !(init.body instanceof FormData)) headers.set('Content-Type', 'application/json');
  if (init.method && !['GET', 'HEAD', 'OPTIONS'].includes(init.method.toUpperCase())) headers.set('X-Requested-With', 'portfolio-admin');
  const response = await fetch(path.startsWith('/api/') ? path : `/api${path}`, { ...init, headers, credentials: 'same-origin' });
  if (!response.ok) {
    let detail = 'Request failed';
    try { const body = await response.json() as ApiDetail; detail = body.detail; } catch { /* Keep generic error for non-JSON responses. */ }
    throw new ApiError(detail, response.status);
  }
  return await response.json() as T;
}

export const api = {
  get: <T>(path: string) => request<T>(path),
  post: <T>(path: string, body?: unknown) => request<T>(path, { method: 'POST', body: body instanceof FormData ? body : JSON.stringify(body ?? {}) }),
  put: <T>(path: string, body?: unknown) => request<T>(path, { method: 'PUT', body: JSON.stringify(body ?? {}) }),
  delete: <T>(path: string) => request<T>(path, { method: 'DELETE' }),
};
