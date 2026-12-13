import { useEffect, useState } from "react";
import { adminApi, type Settings } from "../lib/api";
import { PageHeader, Toast, Toggle } from "../components/ui";
import { useI18n } from "../lib/i18n";

export function SettingsPage() {
  const { t } = useI18n();
  const [form, setForm] = useState<Settings | null>(null);
  const [saving, setSaving] = useState(false);
  const [toast, setToast] = useState<{ message: string; tone: "ok" | "error" } | null>(null);

  useEffect(() => {
    adminApi.settings().then(setForm).catch((err) => setToast({ message: err.message, tone: "error" }));
  }, []);

  const notify = (message: string, tone: "ok" | "error" = "ok") => {
    setToast({ message, tone });
    window.setTimeout(() => setToast(null), 3000);
  };

  const save = async () => {
    if (!form) return;
    setSaving(true);
    try {
      const updated = await adminApi.saveSettings({
        mandatory_subscription: form.mandatory_subscription,
        referral_points: form.referral_points,
        referral_welcome_text: form.referral_welcome_text,
        notifications_enabled: form.notifications_enabled,
        maintenance_mode: form.maintenance_mode,
        bot_welcome_text: form.bot_welcome_text,
      });
      setForm(updated);
      notify(t("Settings saved"));
    } catch (err) {
      notify(err instanceof Error ? err.message : t("Save failed (superadmin role required)"), "error");
    } finally {
      setSaving(false);
    }
  };

  if (!form) {
    return (
      <div>
        <PageHeader title={t("Settings")} subtitle={t("Bot, subscription and referral configuration")} />
        <div className="card h-64 animate-pulse" />
      </div>
    );
  }

  return (
    <div>
      {toast && <Toast message={toast.message} tone={toast.tone} />}
      <PageHeader
        title={t("Settings")}
        subtitle={t("Bot, subscription and referral configuration")}
        actions={
          <button className="btn-primary" onClick={save} disabled={saving}>
            {saving ? t("Saving…") : t("Save settings")}
          </button>
        }
      />

      <div className="grid gap-4 lg:grid-cols-2">
        <div className="card space-y-3 p-5">
          <h2 className="font-display text-sm font-bold text-white">{t("Subscription & access")}</h2>
          <Toggle
            checked={form.mandatory_subscription}
            onChange={(v) => setForm({ ...form, mandatory_subscription: v })}
            label={t("Mandatory channel subscription")}
          />
          <p className="text-[11px] leading-relaxed text-slate-500">
            {t("When enabled, users must join every channel marked as “Require subscription” before the bot unlocks. Membership is verified with Telegram getChatMember.")}
          </p>
          <Toggle
            checked={form.notifications_enabled}
            onChange={(v) => setForm({ ...form, notifications_enabled: v })}
            label={t("Send notifications to users")}
          />
          <Toggle
            checked={form.maintenance_mode}
            onChange={(v) => setForm({ ...form, maintenance_mode: v })}
            label={t("Maintenance mode")}
          />
        </div>

        <div className="card space-y-3 p-5">
          <h2 className="font-display text-sm font-bold text-white">{t("Referrals")}</h2>
          <div>
            <label className="label">{t("Points per successful invite")}</label>
            <input
              type="number"
              min={0}
              className="input"
              value={form.referral_points}
              onChange={(e) => setForm({ ...form, referral_points: Number(e.target.value) })}
            />
          </div>
          <div>
            <label className="label">{t("Referral welcome text")}</label>
            <textarea
              rows={3}
              className="input"
              value={form.referral_welcome_text}
              onChange={(e) => setForm({ ...form, referral_welcome_text: e.target.value })}
            />
          </div>
          <p className="text-[11px] leading-relaxed text-slate-500">
            {t("Anti-abuse: each referrer can earn points for at most 25 invites per day, and self-referral is blocked.")}
          </p>
        </div>

        <div className="card space-y-3 p-5">
          <h2 className="font-display text-sm font-bold text-white">{t("Bot")}</h2>
          <div className="flex items-center justify-between rounded-xl border border-white/[0.06] bg-panel-950/40 px-3 py-2.5">
            <span className="text-xs text-slate-400">{t("Bot username")}</span>
            <span className="text-xs font-semibold text-slate-200">@{form.bot_username}</span>
          </div>
          <div className="flex items-center justify-between rounded-xl border border-white/[0.06] bg-panel-950/40 px-3 py-2.5">
            <span className="text-xs text-slate-400">{t("Bot token")}</span>
            <span className={`badge ${form.bot_configured ? "bg-emerald-400/10 text-emerald-300" : "bg-rose-400/10 text-rose-300"}`}>
              {form.bot_configured ? t("configured") : t("missing")}
            </span>
          </div>
          <div>
            <label className="label">{t("Custom welcome text")}</label>
            <textarea
              rows={3}
              className="input"
              placeholder={t("Shown under the /start welcome message")}
              value={form.bot_welcome_text}
              onChange={(e) => setForm({ ...form, bot_welcome_text: e.target.value })}
            />
          </div>
          <p className="text-[10px] leading-relaxed text-slate-500">
            {t("Secrets stay in backend environment variables. The dashboard never receives the bot token.")}
          </p>
        </div>

        <div className="card space-y-2 p-5">
          <h2 className="font-display text-sm font-bold text-white">{t("Security notes")}</h2>
          {[
            "Telegram initData is verified with HMAC-SHA256 before login.",
            "Admin routes require a signed admin token and role check.",
            "Settings changes require the superadmin role.",
            "Uploads accept images only, with a size limit.",
            "All admin actions are written to the audit log.",
          ].map((item) => (
            <div key={item} className="flex gap-2 text-[11px] leading-relaxed text-slate-400">
              <span className="text-emerald-400">✓</span> {t(item)}
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
