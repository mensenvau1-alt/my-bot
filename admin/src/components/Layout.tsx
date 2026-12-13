import { NavLink, Outlet, useLocation } from "react-router-dom";
import { useEffect, useState } from "react";
import { useAdminAuth } from "../lib/auth";
import { LanguageSwitch, useI18n } from "../lib/i18n";

const nav = [
  { to: "/", key: "Dashboard", icon: "▦", end: true },
  { to: "/anime", key: "Anime", icon: "🎬" },
  { to: "/genres", key: "Genres", icon: "🎭" },
  { to: "/channels", key: "Channels", icon: "📡" },
  { to: "/users", key: "Users", icon: "👥" },
  { to: "/broadcast", key: "Broadcast", icon: "📣" },
  { to: "/settings", key: "Settings", icon: "⚙️" },
  { to: "/logs", key: "Logs", icon: "📜" },
];

export function Layout() {
  const { admin, logout } = useAdminAuth();
  const { t } = useI18n();
  const location = useLocation();
  const [open, setOpen] = useState(false);

  useEffect(() => setOpen(false), [location.pathname]);

  return (
    <div className="flex min-h-screen">
      <aside
        className={`fixed inset-y-0 left-0 z-40 w-[248px] border-r border-white/[0.06] bg-panel-900/95 backdrop-blur-xl transition-transform lg:translate-x-0 ${
          open ? "translate-x-0" : "-translate-x-full"
        }`}
      >
        <div className="flex items-center gap-2.5 px-5 py-5">
          <div className="grid h-9 w-9 place-items-center rounded-xl bg-gradient-to-br from-accent-400 to-brand-500 font-display text-sm font-black text-panel-950">
            A
          </div>
          <div>
            <div className="font-display text-[15px] font-extrabold tracking-tight">AniVerse</div>
            <div className="text-[9px] font-bold uppercase tracking-[0.2em] text-accent-400/80">{t("Admin console")}</div>
          </div>
        </div>
        <nav className="mt-2 space-y-0.5 px-3">
          {nav.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.end}
              className={({ isActive }) =>
                `flex items-center gap-3 rounded-xl px-3 py-2.5 text-[13px] font-medium transition ${
                  isActive ? "bg-accent-400/10 text-accent-300" : "text-slate-400 hover:bg-white/[0.04] hover:text-slate-200"
                }`
              }
            >
              <span className="w-4 text-center text-[13px]">{item.icon}</span>
              {t(item.key)}
            </NavLink>
          ))}
        </nav>
        <div className="absolute inset-x-3 bottom-4 rounded-xl border border-white/[0.06] bg-panel-850/80 p-3">
          <p className="truncate text-xs font-semibold text-slate-200">{admin?.name || "Admin"}</p>
          <p className="truncate text-[10px] text-slate-500">{admin?.email}</p>
          <span className="mt-1.5 inline-flex rounded-full bg-brand-500/15 px-2 py-0.5 text-[9px] font-bold uppercase tracking-wide text-brand-400">
            {admin?.role}
          </span>
          <button onClick={logout} className="mt-2.5 w-full rounded-lg bg-white/[0.05] py-1.5 text-[11px] font-semibold text-slate-300 hover:bg-white/10">
            {t("Sign out")}
          </button>
        </div>
      </aside>

      {open && <div className="fixed inset-0 z-30 bg-black/60 lg:hidden" onClick={() => setOpen(false)} />}

      <div className="flex min-w-0 flex-1 flex-col lg:pl-[248px]">
        <header className="sticky top-0 z-20 flex items-center justify-between border-b border-white/[0.06] bg-panel-950/80 px-4 py-3 backdrop-blur-xl lg:px-8">
          <button className="rounded-lg border border-white/10 px-2.5 py-1.5 text-sm lg:hidden" onClick={() => setOpen(true)}>
            ☰
          </button>
          <div className="hidden text-xs text-slate-500 lg:block">{t("Manage your anime platform")}</div>
          <div className="flex items-center gap-3">
            <LanguageSwitch />
            <a href={import.meta.env.VITE_MINIAPP_URL || "http://localhost:3000"} target="_blank" rel="noreferrer" className="btn-ghost !px-3 !py-1.5 !text-xs">
              {t("Open Mini App ↗")}
            </a>
          </div>
        </header>
        <main className="min-w-0 flex-1 px-4 py-5 lg:px-8 lg:py-7">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
