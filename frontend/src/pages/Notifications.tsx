import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { endpoints, type Notification } from "../lib/api";
import { EmptyState, Loader } from "../components/ui";
import { CheckIcon } from "../components/Icons";
import { useI18n } from "../lib/i18n";

function timeAgo(iso: string, t: (key: string, vars?: Record<string, string | number>) => string) {
  const diff = Date.now() - new Date(iso).getTime();
  const mins = Math.floor(diff / 60000);
  if (mins < 1) return t("just now");
  if (mins < 60) return t("{count}m ago", { count: mins });
  const hours = Math.floor(mins / 60);
  if (hours < 24) return t("{count}h ago", { count: hours });
  const days = Math.floor(hours / 24);
  if (days < 7) return t("{count}d ago", { count: days });
  return new Date(iso).toLocaleDateString();
}

const kindIcon: Record<string, string> = {
  episode: "🎬",
  anime: "✨",
  system: "📣",
  referral: "🎁",
};

export function NotificationsPage() {
  const { t } = useI18n();
  const [items, setItems] = useState<Notification[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = () => {
    endpoints
      .notifications()
      .then(setItems)
      .catch((err) => setError(err.message));
  };

  useEffect(load, []);

  const markAll = async () => {
    await endpoints.readAll().catch(() => undefined);
    setItems((prev) => prev?.map((n) => ({ ...n, is_read: true })) ?? null);
  };

  const markOne = async (note: Notification) => {
    if (note.is_read) return;
    setItems((prev) => prev?.map((n) => (n.id === note.id ? { ...n, is_read: true } : n)) ?? null);
    await endpoints.readNotification(note.id).catch(() => undefined);
  };

  const unread = items?.filter((n) => !n.is_read).length ?? 0;

  return (
    <div className="space-y-4">
      <div className="flex items-end justify-between">
        <div>
          <h1 className="font-display text-[26px] font-extrabold tracking-tight">{t("Notifications")}</h1>
          <p className="mt-0.5 text-xs text-white/45">
            {unread > 0 ? t("{count} unread", { count: unread }) : t("You are all caught up")}
          </p>
        </div>
        {unread > 0 && (
          <button onClick={markAll} className="flex items-center gap-1 text-xs font-semibold text-bloom-300">
            <CheckIcon /> {t("Mark all read")}
          </button>
        )}
      </div>

      {error ? (
        <EmptyState icon="⚠️" title={t("Could not load notifications")} text={error} />
      ) : !items ? (
        <Loader label={t("Loading notifications")} />
      ) : items.length === 0 ? (
        <EmptyState icon="🔔" title={t("No notifications yet")} text={t("New anime and episode alerts will show up here.")} />
      ) : (
        <div className="space-y-2">
          {items.map((note) => {
            const content = (
              <div
                className={`flex gap-3 rounded-2xl border p-3.5 transition ${
                  note.is_read
                    ? "border-white/[0.05] bg-ink-800/40"
                    : "border-bloom-500/25 bg-bloom-500/[0.07]"
                }`}
                onClick={() => markOne(note)}
              >
                <div className="grid h-9 w-9 shrink-0 place-items-center rounded-xl bg-white/[0.06] text-base">
                  {kindIcon[note.kind] || "🔔"}
                </div>
                <div className="min-w-0 flex-1">
                  <div className="flex items-start justify-between gap-2">
                    <p className="text-[13px] font-semibold leading-snug">{note.title}</p>
                    {!note.is_read && <span className="mt-1 h-1.5 w-1.5 shrink-0 rounded-full bg-bloom-500" />}
                  </div>
                  <p className="mt-1 line-clamp-3 text-xs leading-relaxed text-white/50">{note.body}</p>
                  <p className="mt-1.5 text-[10px] text-white/30">{timeAgo(note.created_at, t)}</p>
                </div>
              </div>
            );
            return note.anime_id ? (
              <Link key={`${note.id}-${note.created_at}`} to="/catalog" className="block active:opacity-80">
                {content}
              </Link>
            ) : (
              <div key={`${note.id}-${note.created_at}`}>{content}</div>
            );
          })}
        </div>
      )}
    </div>
  );
}
