import { createContext, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import { adminApi, getToken, setToken, type Admin } from "./api";

type AuthState = { admin: Admin | null; loading: boolean; login: (email: string, password: string) => Promise<void>; logout: () => void };

const Ctx = createContext<AuthState | null>(null);

export function AdminAuthProvider({ children }: { children: ReactNode }) {
  const [admin, setAdmin] = useState<Admin | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!getToken()) {
      setLoading(false);
      return;
    }
    adminApi
      .me()
      .then((data) => setAdmin(data.admin))
      .catch(() => setToken(null))
      .finally(() => setLoading(false));
  }, []);

  const value = useMemo<AuthState>(
    () => ({
      admin,
      loading,
      login: async (email, password) => {
        const data = await adminApi.login(email, password);
        setToken(data.access_token);
        setAdmin(data.admin);
      },
      logout: () => {
        setToken(null);
        setAdmin(null);
      },
    }),
    [admin, loading],
  );

  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export function useAdminAuth() {
  const ctx = useContext(Ctx);
  if (!ctx) throw new Error("useAdminAuth outside provider");
  return ctx;
}
