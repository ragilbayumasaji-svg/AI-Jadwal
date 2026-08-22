export const API_BASE = process.env.NEXT_PUBLIC_API_BASE || 'http://103.250.10.123:8000';

export async function apiFetch(path: string, options: RequestInit = {}) {
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
    ...(options.headers as Record<string, string> | undefined),
  };
  return fetch(`${API_BASE}${path}`, { ...options, headers });
}
