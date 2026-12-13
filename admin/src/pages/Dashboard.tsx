import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { adminApi, type Stats } from "../lib/api";
import { PageHeader, StatCard } from "../components/ui";
import { useI18n } from "../lib/i18n";

export function DashboardPage() {
  const { t } = useI18n();
  const [stats, setStats] = useState<Stats | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    adminApi.stats().then(setStats).catch((err) => setError(err.message));
  }, []);

  if (error) {
    return (
      <div className="card p-6 text-sm text-rose-300">
        {t("Could not load statistics: {error}", { error })}
      </div>
    );
  }

  if (!stats) {
    return (
      <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
        {Array.from({ length: 8 }).map((_, i) => (
          <div key={i} className="card h-[104px] animate-pulse" />
        ))}
      </div>
    );
  }

  const maxSignups = Math.max(...stats.signups_7d.map((d) => d.count), 1);
  const maxViews = Math.max(...stats.top_anime.map((a) => a.views), 1);

  return (
    <div>
      <PageHeader
        title={t("Dashboard")}
        subtitle={t("Platform health at a glance")}
        actions={
          <>
            <Link to="/anime/new" className="btn-ghost">
              {t("+ Add anime")}
            </Link>
            <Link to="/broadcast" className="btn-primary">
              {t("Send broadcast")}
            </Link>
          </>
        }
      />

      <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard label={t("Total users")} value={stats.total_users.toLocaleString()} hint={t("{count} new today", { count: stats.new_users_today })} />
        <StatCard label={t("Active users (7d)")} value={stats.active_users.toLocaleString()} hint={t("{count} banned", { count: stats.banned_users })} tone="emerald" />
        <StatCard label={t("Anime titles")} value={stats.total_anime.toLocaleString()} hint={t("{count} episodes", { count: stats.total_episodes })} tone="brand" />
        <StatCard label={t("Views")} value={stats.total_views.toLocaleString()} hint={t("{count} favorites", { count: stats.total_favorites })} tone="amber" />
        <StatCard label={t("Connected channels")} value={stats.total_channels} hint={t("Posting + subscription")} tone="brand" />
        <StatCard label={t("Scheduled posts")} value={stats.scheduled_posts} hint={t("Waiting in queue")} tone="amber" />
        <StatCard label={t("Sent posts")} value={stats.sent_posts} hint={t("Channel history")} tone="emerald" />
        <StatCard label={t("Banned users")} value={stats.banned_users} hint={t("Moderation")} tone="rose" />
      </div>

      <div className="mt-5 grid gap-4 lg:grid-cols-2">
        <div className="card p-5">
          <div className="mb-5 flex items-center justify-between">
            <h2 className="font-display text-sm font-bold text-white">{t("Signups — last 7 days")}</h2>
            <span className="text-[11px] text-slate-500">
              {t("{count} total", { count: stats.signups_7d.reduce((a, b) => a + b.count, 0) })}
            </span>
          </div>
          <div className="flex h-40 items-end gap-2.5">
            {stats.signups_7d.map((day) => (
              <div key={day.date} className="flex flex-1 flex-col items-center gap-2">
                <span className="text-[10px] font-semibold text-slate-400">{day.count}</span>
                <div className="flex w-full flex-1 items-end">
                  <div
                    className="w-full rounded-t-lg bg-gradient-to-t from-brand-500/40 to-accent-400/80 transition-all"
                    style={{ height: `${Math.max((day.count / maxSignups) * 100, 3)}%` }}
                  />
                </div>
                <span className="text-[9px] text-slate-600">{day.date.slice(5)}</span>
              </div>
            ))}
          </div>
        </div>

        <div className="card p-5">
          <h2 className="mb-4 font-display text-sm font-bold text-white">{t("Most viewed anime")}</h2>
          <div className="space-y-3">
            {stats.top_anime.length === 0 && <p className="text-xs text-slate-500">{t("No anime yet.")}</p>}
            {stats.top_anime.map((anime, i) => (
              <Link key={anime.id} to={`/anime/${anime.id}`} className="block">
                <div className="mb-1 flex items-center justify-between text-xs">
                  <span className="flex min-w-0 items-center gap-2">
                    <span className="text-slate-600">{String(i + 1).padStart(2, "0")}</span>
                    <span className="truncate font-medium text-slate-200">{anime.title}</span>
                  </span>
                  <span className="ml-2 shrink-0 text-slate-500">
                    {anime.views.toLocaleString()} {t("Views").toLowerCase()} · ★ {anime.rating.toFixed(1)}
                  </span>
                </div>
                <div className="h-1.5 overflow-hidden rounded-full bg-white/[0.06]">
                  <div className="h-full rounded-full bg-gradient-to-r from-brand-500 to-accent-400" style={{ width: `${(anime.views / maxViews) * 100}%` }} />
                </div>
              </Link>
            ))}
          </div>
        </div>
      </div>

      <div className="card mt-4 overflow-hidden">
        <div className="flex items-center justify-between border-b border-white/[0.06] px-5 py-3.5">
          <h2 className="font-display text-sm font-bold text-white">{t("Newest users")}</h2>
          <Link to="/users" className="text-[11px] font-semibold text-accent-400">
            {t("View all →")}
          </Link>
        </div>
        <div className="divide-y divide-white/[0.04]">
          {stats.recent_users.map((user) => (
            <div key={user.id} className="flex items-center justify-between px-5 py-2.5">
              <div className="flex items-center gap-3">
                <div className="grid h-8 w-8 place-items-center rounded-full bg-white/[0.06] text-xs font-bold text-accent-300">
                  {user.name.charAt(0).toUpperCase()}
                </div>
                <div>
                  <p className="text-xs font-medium text-slate-200">{user.name}</p>
                  <p className="text-[10px] text-slate-500">{user.username ? `@${user.username}` : `ID ${user.id}`}</p>
                </div>
              </div>
              <span className="text-[10px] text-slate-600">{new Date(user.created_at).toLocaleDateString()}</span>
            </div>
          ))}
          {stats.recent_users.length === 0 && <p className="px-5 py-6 text-center text-xs text-slate-500">{t("No users yet.")}</p>}
        </div>
      </div>
    </div>
  );
}
