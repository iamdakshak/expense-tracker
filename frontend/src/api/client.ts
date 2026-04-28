const TOKEN_KEY = 'expense_tracker_token';

const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8081').replace(/\/$/, '');

export const tokenStore = {
  get: () => localStorage.getItem(TOKEN_KEY),
  set: (token: string) => localStorage.setItem(TOKEN_KEY, token),
  clear: () => localStorage.removeItem(TOKEN_KEY),
};

export class ApiError extends Error {
  status: number;
  fieldErrors?: Record<string, string>;
  constructor(status: number, message: string, fieldErrors?: Record<string, string>) {
    super(message);
    this.status = status;
    this.fieldErrors = fieldErrors;
  }
}

type Options = {
  method?: string;
  body?: unknown;
  query?: Record<string, string | number | undefined | null>;
};

export async function api<T>(path: string, opts: Options = {}): Promise<T> {
  const headers: Record<string, string> = { 'Content-Type': 'application/json' };
  const token = tokenStore.get();
  if (token) headers.Authorization = `Bearer ${token}`;

  let url = API_BASE_URL + path;
  if (opts.query) {
    const qs = new URLSearchParams();
    Object.entries(opts.query).forEach(([k, v]) => {
      if (v !== undefined && v !== null && v !== '') qs.append(k, String(v));
    });
    const s = qs.toString();
    if (s) url += `?${s}`;
  }

  const res = await fetch(url, {
    method: opts.method ?? 'GET',
    headers,
    body: opts.body !== undefined ? JSON.stringify(opts.body) : undefined,
  });

  if (res.status === 401) {
    tokenStore.clear();
    throw new ApiError(401, 'Unauthorized');
  }

  if (!res.ok) {
    let msg = res.statusText;
    let fieldErrors: Record<string, string> | undefined;
    try {
      const body = await res.json();
      msg = body.message ?? msg;
      fieldErrors = body.fieldErrors;
    } catch { /* non-json body */ }
    throw new ApiError(res.status, msg, fieldErrors);
  }

  if (res.status === 204) return undefined as T;
  const text = await res.text();
  return text ? (JSON.parse(text) as T) : (undefined as T);
}

// API types
export type Category = { id: number; name: string; color: string | null };
export type Expense = {
  id: number;
  amount: number;
  description: string | null;
  date: string;
  categoryId: number | null;
  categoryName: string | null;
};
export type AuthResponse = { token: string; userId: number; username: string };
export type MonthlySummary = {
  month: string;
  total: number;
  byCategory: { categoryId: number | null; categoryName: string; color: string | null; total: number }[];
};
