import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from 'react';

import { api, getErrorMessage } from '../api/client';
import type { Meta, User } from '../types';

interface AuthContextValue {
  user: User | null;
  meta: Meta | null;
  loading: boolean;
  metaError: string | null;
  login: (username: string, password: string) => Promise<void>;
  register: (username: string, password: string) => Promise<void>;
  logout: () => Promise<void>;
  refreshUser: () => Promise<void>;
  reload: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [meta, setMeta] = useState<Meta | null>(null);
  const [loading, setLoading] = useState(true);
  const [metaError, setMetaError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    const [meResult, metaResult] = await Promise.allSettled([
      api.get<User | null>('/api/auth/me'),
      api.get<Meta>('/api/meta'),
    ]);

    if (meResult.status === 'fulfilled') {
      setUser(meResult.value);
    } else {
      setUser(null);
    }

    if (metaResult.status === 'fulfilled') {
      setMeta(metaResult.value);
      setMetaError(null);
    } else {
      setMetaError(getErrorMessage(metaResult.reason));
    }
    setLoading(false);
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const login = useCallback(async (username: string, password: string) => {
    const loggedInUser = await api.post<User>('/api/auth/login', { username, password });
    setUser(loggedInUser);
  }, []);

  const register = useCallback(async (username: string, password: string) => {
    const newUser = await api.post<User>('/api/auth/register', { username, password });
    setUser(newUser);
  }, []);

  const logout = useCallback(async () => {
    try {
      await api.post('/api/auth/logout');
    } finally {
      setUser(null);
    }
  }, []);

  const refreshUser = useCallback(async () => {
    try {
      const me = await api.get<User | null>('/api/auth/me');
      setUser(me);
    } catch {
      setUser(null);
    }
  }, []);

  const value = useMemo<AuthContextValue>(
    () => ({
      user,
      meta,
      loading,
      metaError,
      login,
      register,
      logout,
      refreshUser,
      reload: load,
    }),
    [user, meta, loading, metaError, login, register, logout, refreshUser, load],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth harus dipakai di dalam AuthProvider.');
  }
  return context;
}
