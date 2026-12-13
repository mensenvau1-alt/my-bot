import { useCallback, useEffect, useState } from "react";
import { adminApi, type LogEntry } from "../lib/api";
import { EmptyRow, PageHeader } from "../components/ui";
import { useI18n } from "../lib/i18n";

const levels = ["", "info", "warn", "error"];

export function LogsPage() {
  const { t } = useI18n();
  const [logs, setLogs] = useState<LogEntry[] | null>(null);
  const [level, setLevel] = useState("");

  const load = useCallback(async (value: string) => {
    setLogs(null);
    try {
      setLogs(await adminApi.logs(value));
    } catch {
      setLogs([]);
    }
  }, []);

  useEffect(() => {
    load(level);
  }, [level, load]);

  return (
    <div>
      <PageHeader
        title={t("Logs & errors")}
        subtitle={t("Audit trail for admin actions, referrals and API errors")}
        actions={
          <>
            {levels.map((item) => (
              <button
                key={item || "all"}
                onClick={() => setLevel(item)}
                className={`rounded-xl border px-3 py-2 text-xs font-semibold capitalize ${
                  level === item ? "border-accent-400/50 bg-accent-400/10 text-accent-300" : "border-white/[0.07] text-slate-400"
                }`}
              >
                {item || t("all2")}
              </button>
            ))}
            <button className="btn-ghost !py-2 !text-xs" onClick={() => load(level)}>
              {t("Refresh")}
            </button>
          </>
        }
      />

      <div className="card overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full min-w-[700px]">
            <thead className="border-b border-white/[0.06] bg-white/[0.02]">
              <tr>
                <th className="th">{t("Time")}</th>
                <th className="th">{t("Level")}</th>
                <th className="th">{t("Source")}</th>
                <th className="th">{t("Message")}</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-white/[0.04]">
              {!logs ? (
                <EmptyRow colSpan={4} text={t("Loading…")} />
              ) : logs.length === 0 ? (
                <EmptyRow colSpan={4} text={t("No log entries.")} />
              ) : (
                logs.map((log) => (
                  <tr key={log.id} className="align-top hover:bg-white/[0.02]">
                    <td className="td whitespace-nowrap text-[11px] text-slate-500">{new Date(log.created_at).toLocaleString()}</td>
                    <td className="td">
                      <span
                        className={`badge ${
                          log.level === "error"
                            ? "bg-rose-400/10 text-rose-300"
                            : log.level === "warn"
                              ? "bg-amber-400/10 text-amber-300"
                              : "bg-emerald-400/10 text-emerald-300"
                        }`}
                      >
                        {log.level}
                      </span>
                    </td>
                    <td className="td text-[11px] text-slate-500">{log.source}</td>
                    <td className="td max-w-[520px] break-words font-mono text-[11px] text-slate-300">{log.message}</td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
