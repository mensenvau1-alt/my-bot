import { useState } from "react";
import { Navigate, useNavigate } from "react-router-dom";
import { useAdminAuth } from "../lib/auth";
import { LanguageSwitch, useI18n } from "../lib/i18n";

export function LoginPage() {
  const { admin, login } = useAdminAuth();
  const { t } = useI18n();
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  if (admin) return <Navigate to="/" replace />;

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      await login(email.trim(), password);
      navigate("/", { replace: true });
    } catch (err) {
      setError(err instanceof Error ? err.message : t("Login failed"));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="grid min-h-screen lg:grid-cols-[1.1fr_1fr]">
      <div className="relative hidden overflow-hidden border-r border-white/[0.06] lg:block">
        <div className="absolute inset-0 bg-gradient-to-br from-brand-500/20 via-panel-950 to-accent-400/10" />
        <div className="relative flex h-full flex-col justify-between p-12">
          <div className="flex items-center gap-3">
            <div className="grid h-10 w-10 place-items-center rounded-xl bg-gradient-to-br from-accent-400 to-brand-500 font-display font-black text-panel-950">
              A
            </div>
            <span className="font-display text-lg font-extrabold tracking-tight">AniVerse</span>
          </div>
          <div className="max-w-md">
            <p className="text-[11px] font-bold uppercase tracking-[0.25em] text-accent-400">{t("Admin console")}</p>
            <h1 className="mt-3 font-display text-4xl font-extrabold leading-[1.1] tracking-tight text-white">
              {t("Run your anime platform with confidence.")}
            </h1>
            <p className="mt-4 text-sm leading-relaxed text-slate-400">
              {t("Manage the catalog, episodes, Telegram channels, mandatory subscriptions, broadcasts and analytics — all from one dashboard.")}
            </p>
            <div className="mt-8 grid grid-cols-2 gap-3 text-xs text-slate-400">
              {["Catalog & episodes", "Channel auto-posting", "Referral analytics", "Secure role access"].map((item) => (
                <div key={item} className="flex items-center gap-2 rounded-xl border border-white/[0.06] bg-white/[0.03] px-3 py-2.5">
                  <span className="text-accent-400">✓</span> {t(item)}
                </div>
              ))}
            </div>
          </div>
          <p className="text-[11px] text-slate-600">Telegram Mini App • FastAPI • PostgreSQL</p>
        </div>
      </div>

      <div className="flex items-center justify-center px-6 py-12">
        <form onSubmit={submit} className="w-full max-w-sm">
          <div className="mb-7 flex items-center justify-between lg:hidden">
            <div className="grid h-11 w-11 place-items-center rounded-xl bg-gradient-to-br from-accent-400 to-brand-500 font-display font-black text-panel-950">
              A
            </div>
          </div>
          <div className="mb-4 flex items-center justify-between">
            <h2 className="font-display text-2xl font-extrabold tracking-tight text-white">{t("Sign in")}</h2>
            <LanguageSwitch />
          </div>
          <p className="text-xs text-slate-500">{t("Use your administrator account.")}</p>

          {error && (
            <div className="mt-4 rounded-xl border border-rose-400/30 bg-rose-500/10 px-3 py-2.5 text-xs text-rose-200">{error}</div>
          )}

          <div className="mt-6 space-y-4">
            <div>
              <label className="label" htmlFor="email">
                {t("Email")}
              </label>
              <input
                id="email"
                type="email"
                required
                autoComplete="username"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="input"
                placeholder="admin@animeverse.local"
              />
            </div>
            <div>
              <label className="label" htmlFor="password">
                {t("Password")}
              </label>
              <input
                id="password"
                type="password"
                required
                autoComplete="current-password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="input"
                placeholder="••••••••"
              />
            </div>
            <button className="btn-primary w-full" disabled={loading}>
              {loading ? t("Signing in…") : t("Sign in to dashboard")}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
