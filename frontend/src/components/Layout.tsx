import { useEffect, useState } from "react";
import { Link, NavLink, Outlet, useLocation } from "react-router-dom";
import { endpoints } from "../lib/api";
import { useI18n } from "../lib/i18n";
import { BellIcon, GridIcon, HeartIcon, HomeIcon, SearchIcon, UserIcon } from "./Icons";

const nav = [
  { to: "/", key: "Home", icon: HomeIcon },
  { to: "/catalog", key: "Catalog", icon: GridIcon },
  { to: "/search", key: "Search", icon: SearchIcon },
  { to: "/favorites", key: "Favorites", icon: HeartIcon },
  { to: "/profile", key: "Profile", icon: UserIcon },
];

export function Layout() {
  const location = useLocation();
  const { t } = useI18n();
  const [unread, setUnread] = useState(0);

  useEffect(() => {
    let alive = true;
    endpoints
      .unread()
      .then((r) => alive && setUnread(r.unread))
      .catch(() => undefined);
    return () => {
      alive = false;
    };
  }, [location.pathname]);

  useEffect(() => {
    window.scrollTo({ top: 0, behavior: "instant" as ScrollBehavior });
  }, [location.pathname]);

  return (
    <div className="mx-auto flex min-h-screen w-full max-w-[560px] flex-col">
      <header className="sticky top-0 z-30 glass border-x-0 border-t-0">
        <div className="flex items-center justify-between px-5 py-3.5">
          <Link to="/" className="flex items-center gap-2.5">
            <div className="grid h-9 w-9 place-items-center rounded-xl bg-gradient-to-br from-bloom-500 to-iris-500 text-[15px] font-black shadow-glow">
              A
            </div>
            <div className="leading-none">
              <div className="font-display text-[17px] font-extrabold tracking-tight">
                Ani<span className="gradient-text">Verse</span>
              </div>
              <div className="mt-1 text-[9px] font-semibold uppercase tracking-[0.22em] text-white/35">
                {t("Inside Telegram")}
              </div>
            </div>
          </Link>
          <Link
            to="/notifications"
            className="relative grid h-10 w-10 place-items-center rounded-full border border-white/10 bg-white/[0.05] text-white/75 transition active:scale-95"
            aria-label={t("Notifications")}
          >
            <BellIcon className="h-5 w-5" />
            {unread > 0 && (
              <span className="absolute -right-0.5 -top-0.5 grid h-[18px] min-w-[18px] place-items-center rounded-full bg-bloom-500 px-1 text-[10px] font-bold">
                {unread > 9 ? "9+" : unread}
              </span>
            )}
          </Link>
        </div>
      </header>

      <main className="flex-1 px-5 pb-28 pt-4">
        <Outlet />
      </main>

      <nav className="fixed bottom-0 left-1/2 z-30 w-full max-w-[560px] -translate-x-1/2 border-t border-white/[0.07] bg-ink-950/85 px-3 pb-1 pt-2 backdrop-blur-2xl safe-bottom">
        <div className="flex items-center justify-around">
          {nav.map(({ to, key, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              end={to === "/"}
              className={({ isActive }) =>
                `flex w-14 flex-col items-center gap-1 rounded-2xl py-1.5 transition ${
                  isActive ? "text-bloom-400" : "text-white/40 hover:text-white/70"
                }`
              }
            >
              {({ isActive }) => (
                <>
                  <Icon filled={isActive && (to === "/" || to === "/favorites" || to === "/profile")} />
                  <span className="text-[10px] font-semibold">{t(key)}</span>
                </>
              )}
            </NavLink>
          ))}
        </div>
      </nav>
    </div>
  );
}
