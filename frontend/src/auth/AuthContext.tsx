import { createContext, useContext, useEffect, useState, ReactNode } from 'react';
import { api, tokenStore, AuthResponse } from '../api/client';

type AuthState = { userId: number; username: string } | null;

type AuthContextValue = {
  user: AuthState;
  loading: boolean;
  login: (username: string, password: string) => Promise<void>;
  register: (username: string, email: string, password: string) => Promise<void>;
  logout: () => void;
};

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

const USER_KEY = 'expense_tracker_user';

function readUser(): AuthState {
  const raw = localStorage.getItem(USER_KEY);
  if (!raw) return null;
  try { return JSON.parse(raw); } catch { return null; }
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<AuthState>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (tokenStore.get()) setUser(readUser());
    setLoading(false);
  }, []);

  function persist(res: AuthResponse) {
    tokenStore.set(res.token);
    const u = { userId: res.userId, username: res.username };
    localStorage.setItem(USER_KEY, JSON.stringify(u));
    setUser(u);
  }

  async function login(username: string, password: string) {
    const res = await api<AuthResponse>('/api/auth/login', {
      method: 'POST',
      body: { username, password },
    });
    persist(res);
  }

  async function register(username: string, email: string, password: string) {
    const res = await api<AuthResponse>('/api/auth/register', {
      method: 'POST',
      body: { username, email, password },
    });
    persist(res);
  }

  function logout() {
    tokenStore.clear();
    localStorage.removeItem(USER_KEY);
    setUser(null);
  }

  return (
    <AuthContext.Provider value={{ user, loading, login, register, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used within AuthProvider');
  return ctx;
}
