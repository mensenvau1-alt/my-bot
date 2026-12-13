import { useCallback, useEffect, useState } from "react";
import { adminApi, type AdminUser } from "../lib/api";
import { EmptyRow, PageHeader, Toast } from "../components/ui";
import { useI18n } from "../lib/i18n";

export function UsersPage() {
  const { t } = useI18n();
  const [items, setItems] = useState<AdminUser[] | null>(null);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [query, setQuery] = useState("");
  const [filter, setFilter] = useState<"all" | "active" | "banned">("all");
  const [toast, setToast] = useState<string | null>(null);

  const load = useCallback(
    async (q: string, p: number, banned?: boolean) => {
      try {
        const data = await adminApi.users(q, p, banned);
        setItems(data.items);
        setTotal(data.total);
        setPage(data.page);
      } catch (err) {
        setItems([]);
        setToast(err instanceof Error ? err.message : t("Could not load users"));
      }
    },
    [t],
  );

  useEffect(() => {
    const timer = window.setTimeout(() => load(query, 1, filter === "all" ? undefined : filter === "banned"), 250);
    return () => window.clearTimeout(timer);
  }, [query, filter, load]);

  const notify = (message: string) => {
    setToast(message);
    window.setTimeout(() => setToast(null), 2600);
  };

  const ban = async (user: AdminUser) => {
    const reason = window.prompt(t("Ban {name}? Give a reason:", { name: user.first_name }), t("Violated the platform rules"));
    if (reason === null) return;
    try {
      await adminApi.banUser(user.id, reason);
      notify(t("User banned"));
      load(query, page, filter === "all" ? undefined : filter === "banned");
    } catch (err) {
      notify(err instanceof Error ? err.message : t("Ban failed"));
    }
  };

  const unban = async (user: AdminUser) => {
    try {
      await adminApi.unbanUser(user.id);
      notify(t("User unbanned"));
      load(query, page, filter === "all" ? undefined : filter === "banned");
    } catch (err) {
      notify(err instanceof Error ? err.message : t("Unban failed"));
    }
  };

  return (
    <div>
      {toast && <Toast message={toast} />}
      <PageHeader title={t("Users")} subtitle={t("{count} registered", { count: total })} />

      <div className="mb-4 flex flex-wrap items-center gap-2">
        <input className="input max-w-xs" placeholder={t("Search name, @username or ID…")} value={query} onChange={(e) => setQuery(e.target.value)} />
        <div className="flex gap-1.5">
          {(["all", "active", "banned"] as const).map((f) => (
            <button
              key={f}
              onClick={() => setFilter(f)}
              className={`rounded-xl border px-3 py-2 text-xs font-semibold ${
                filter === f ? "border-accent-400/50 bg-accent-400/10 text-accent-300" : "border-white/[0.07] text-slate-400"
              }`}
            >
              {t(f)}
            </button>
          ))}
        </div>
      </div>

      <div className="card overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full min-w-[760px]">
            <thead className="border-b border-white/[0.06] bg-white/[0.02]">
              <tr>
                <th className="th">{t("User")}</th>
                <th className="th">{t("Telegram ID")}</th>
                <th className="th">{t("Views")}</th>
                <th className="th">{t("Points")}</th>
                <th className="th">{t("Joined")}</th>
                <th className="th">{t("Status")}</th>
                <th className="th text-right">{t("Action")}</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-white/[0.04]">
              {!items ? (
                <EmptyRow colSpan={7} text={t("Loading…")} />
              ) : items.length === 0 ? (
                <EmptyRow colSpan={7} text={t("No users found.")} />
              ) : (
                items.map((user) => (
                  <tr key={user.id} className="hover:bg-white/[0.02]">
                    <td className="td">
                      <div className="flex items-center gap-2.5">
                        <div className="grid h-8 w-8 place-items-center rounded-full bg-white/[0.06] text-xs font-bold text-accent-300">
                          {user.first_name.charAt(0).toUpperCase()}
                        </div>
                        <div>
                          <p className="text-xs font-semibold text-slate-200">{user.first_name}</p>
                          <p className="text-[10px] text-slate-500">{user.username ? `@${user.username}` : "—"}</p>
                        </div>
                      </div>
                    </td>
                    <td className="td text-[11px] text-slate-500">{user.telegram_id}</td>
                    <td className="td">{user.views}</td>
                    <td className="td">{user.points}</td>
                    <td className="td text-[11px] text-slate-500">{new Date(user.created_at).toLocaleDateString()}</td>
                    <td className="td">
                      <span className={`badge ${user.is_banned ? "bg-rose-400/10 text-rose-300" : "bg-emerald-400/10 text-emerald-300"}`}>
                        {user.is_banned ? t("banned") : t("active")}
                      </span>
                    </td>
                    <td className="td text-right">
                      {user.is_banned ? (
                        <button className="rounded-lg border border-emerald-400/30 px-2.5 py-1 text-[11px] font-semibold text-emerald-300 hover:bg-emerald-400/10" onClick={() => unban(user)}>
                          {t("Unban")}
                        </button>
                      ) : (
                        <button className="rounded-lg border border-rose-500/30 px-2.5 py-1 text-[11px] font-semibold text-rose-300 hover:bg-rose-500/10" onClick={() => ban(user)}>
                          {t("Ban")}
                        </button>
                      )}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>

      <div className="mt-4 flex items-center justify-between text-xs text-slate-500">
        <span>
          {t("Page")} {page} / {Math.max(Math.ceil(total / 25), 1)}
        </span>
        <div className="flex gap-2">
          <button
            className="btn-ghost !py-1.5 !text-xs"
            disabled={page <= 1}
            onClick={() => load(query, page - 1, filter === "all" ? undefined : filter === "banned")}
          >
            {t("Previous")}
          </button>
          <button
            className="btn-ghost !py-1.5 !text-xs"
            disabled={page >= Math.ceil(total / 25)}
            onClick={() => load(query, page + 1, filter === "all" ? undefined : filter === "banned")}
          >
            {t("Next")}
          </button>
        </div>
      </div>
    </div>
  );
}
