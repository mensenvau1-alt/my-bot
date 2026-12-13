import { useEffect, useState } from "react";
import { adminApi, type Broadcast } from "../lib/api";
import { EmptyRow, PageHeader, StatusBadge, Toast, Toggle } from "../components/ui";
import { useI18n } from "../lib/i18n";

export function BroadcastPage() {
  const { t } = useI18n();
  const [history, setHistory] = useState<Broadcast[]>([]);
  const [text, setText] = useState("");
  const [imageUrl, setImageUrl] = useState("");
  const [onlyActive, setOnlyActive] = useState(true);
  const [sending, setSending] = useState(false);
  const [toast, setToast] = useState<{ message: string; tone: "ok" | "error" } | null>(null);

  const load = () => adminApi.broadcasts().then(setHistory).catch(() => undefined);
  useEffect(() => {
    load();
  }, []);

  const notify = (message: string, tone: "ok" | "error" = "ok") => {
    setToast({ message, tone });
    window.setTimeout(() => setToast(null), 3200);
  };

  const send = async () => {
    if (text.trim().length < 2) {
      notify(t("Write a message first"), "error");
      return;
    }
    if (!window.confirm(t("Send this broadcast to all matching users?"))) return;
    setSending(true);
    try {
      await adminApi.sendBroadcast({ text: text.trim(), image_url: imageUrl.trim() || null, only_active: onlyActive });
      notify(t("Broadcast started. Also saved as an in-app notification."));
      setText("");
      setImageUrl("");
      load();
    } catch (err) {
      notify(err instanceof Error ? err.message : t("Broadcast failed"), "error");
    } finally {
      setSending(false);
    }
  };

  return (
    <div>
      {toast && <Toast message={toast.message} tone={toast.tone} />}
      <PageHeader title={t("Broadcast")} subtitle={t("Send a message to bot users and the Mini App inbox")} />

      <div className="grid gap-4 lg:grid-cols-[1.3fr_1fr]">
        <div className="card p-5">
          <h2 className="mb-3 font-display text-sm font-bold text-white">{t("New broadcast")}</h2>
          <label className="label">{t("Message (HTML supported)")}</label>
          <textarea rows={7} className="input resize-y" value={text} onChange={(e) => setText(e.target.value)} placeholder={t("🎬 New episode is out now!")} />
          <p className="mt-1 text-right text-[10px] text-slate-500">{text.length}/4000</p>
          <label className="label mt-2">{t("Image URL (optional)")}</label>
          <input className="input" value={imageUrl} onChange={(e) => setImageUrl(e.target.value)} placeholder="https://…/image.jpg" />
          <div className="mt-3">
            <Toggle checked={onlyActive} onChange={setOnlyActive} label={t("Send only to users active in the last 30 days")} />
          </div>
          <button className="btn-primary mt-4 w-full" onClick={send} disabled={sending}>
            {sending ? t("Starting…") : t("Send broadcast")}
          </button>
          <p className="mt-2 text-[10px] leading-relaxed text-slate-500">
            {t("Requires BOT_TOKEN. Users who blocked the bot are counted as failed. Broadcast also appears in the Mini App notification inbox.")}
          </p>
        </div>

        <div className="card overflow-hidden">
          <div className="border-b border-white/[0.06] px-5 py-3.5">
            <h2 className="font-display text-sm font-bold text-white">{t("History")}</h2>
          </div>
          <div className="max-h-[520px] overflow-y-auto">
            <table className="w-full">
              <thead className="bg-white/[0.02]">
                <tr>
                  <th className="th">{t("Message")}</th>
                  <th className="th">{t("Status")}</th>
                  <th className="th text-right">{t("Sent")}</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-white/[0.04]">
                {history.length === 0 ? (
                  <EmptyRow colSpan={3} text={t("No broadcasts yet.")} />
                ) : (
                  history.map((item) => (
                    <tr key={item.id}>
                      <td className="td">
                        <p className="line-clamp-2 max-w-[220px] text-xs">{item.text}</p>
                        <p className="text-[10px] text-slate-600">
                          {new Date(item.created_at).toLocaleString()} · {item.created_by || "admin"}
                        </p>
                      </td>
                      <td className="td">
                        <StatusBadge status={item.status} />
                      </td>
                      <td className="td text-right text-[11px] text-slate-400">
                        {item.sent_count}
                        <span className="text-rose-300"> / {item.failed_count}</span>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  );
}
