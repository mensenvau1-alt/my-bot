import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import { ApiError, endpoints, getToken, setToken, type Profile } from "./api";
import { tg } from "./telegram";

type AuthState = {
  loading: boolean;
  profile: Profile | null;
  error: string | null;
  refresh: () => Promise<void>;
  loginDev: () => Promise<void>;
};

const AuthContext = createContext<AuthState | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [loading, setLoading] = useState(true);
  const [profile, setProfile] = useState<Profile | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [startParam] = useState(() => new URLSearchParams(window.location.search).get("tgWebAppStartParam") || undefined);

  const refresh = useCallback(async () => {
    try {
      const data = await endpoints.profile();
      setProfile(data);
      setError(null);
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) {
        setToken(null);
        setProfile(null);
      } else {
        setError(err instanceof Error ? err.message : "Could not load profile");
      }
    }
  }, []);

  const loginDev = useCallback(async () => {
    setLoading(true);
    try {
      const data = await endpoints.devLogin();
      setToken(data.access_token);
      setProfile(data.profile);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Developer login is disabled");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    let alive = true;
    (async () => {
      try {
        if (getToken()) {
          await refresh();
          return;
        }
        const initData = tg()?.initData;
        if (initData) {
          const data = await endpoints.telegramLogin(initData, startParam);
          if (!alive) return;
          setToken(data.access_token);
          setProfile(data.profile);
          return;
        }
        const status = await endpoints.authStatus();
        if (status.dev_auth) {
          const data = await endpoints.devLogin();
          if (!alive) return;
          setToken(data.access_token);
          setProfile(data.profile);
        } else {
          setError("Open this app inside Telegram to sign in.");
        }
      } catch (err) {
        if (alive) setError(err instanceof Error ? err.message : "Sign in failed");
      } finally {
        if (alive) setLoading(false);
      }
    })();
    return () => {
      alive = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const value = useMemo(
    () => ({ loading, profile, error, refresh, loginDev }),
    [loading, profile, error, refresh, loginDev],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}
