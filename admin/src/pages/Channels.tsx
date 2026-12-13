import { useEffect, useState } from "react";
import { adminApi, type Channel, type ChannelPost } from "../lib/api";
import { EmptyRow, Modal, PageHeader, StatusBadge, Toast, Toggle } from "../components/ui";
import { useI18n } from "../lib/i18n";

const blank = { chat_id: "", title: "", username: "", invite_link: "", require_subscription: false, auto_post: true, is_active: true };

export function ChannelsPage() {
  const { t } = useI18n();
  const [channels, setChannels] = useState<Channel[] | null>(null);
  const [posts, setPosts] = useState<ChannelPost[]>([]);
  const [modal, setModal] = useState(false);
  const [editing, setEditing] = useState<Channel | null>(null);
  const [form, setForm] = useState({ ...blank });
  const [toast, setToast] = useState<{ message: string; tone: "ok" | "error" } | null>(null);

  const notify = (message: string, tone: "ok" | "error" = "ok") => {
    setToast({ message, tone });
    window.setTimeout(() => setToast(null), 3200);
  };

  const load = async () => {
    try {
      setChannels(await adminApi.channels());
      setPosts(await adminApi.posts());
    } catch (err) {
      setChannels([]);
      notify(err instanceof Error ? err.message : t("Could not load channels"), "error");
    }
  };

  useEffect(() => {
    load();
  }, []);

  const open = (channel?: Channel) => {
    setEditing(channel || null);
    setForm(
      channel
        ? {
            chat_id: channel.chat_id,
            title: channel.title,
            username: channel.username || "",
            invite_link: channel.invite_link,
            require_subscription: channel.require_subscription,
            auto_post: channel.auto_post,
            is_active: channel.is_active,
          }
        : { ...blank },
    );
    setModal(true);
  };

  const save = async () => {
    if (!form.chat_id.trim() || !form.title.trim()) {
      notify(t("Channel ID and title are required"), "error");
      return;
    }
    try {
      const payload = { ...form, username: form.username || null, invite_link: form.invite_link || null };
      if (editing) await adminApi.updateChannel(editing.id, payload);
      else await adminApi.createChannel(payload);
      setModal(false);
      load();
      notify(editing ? t("Channel updated") : t("Channel connected"));
    } catch (err) {
      notify(err instanceof Error ? err.message : t("Save failed"), "error");
    }
  };

  const verify = async (channel: Channel) => {
    try {
      const result = await adminApi.verifyChannel(channel.id);
      notify(result.message, result.bot_is_admin ? "ok" : "error");
    } catch (err) {
      notify(err instanceof Error ? err.message : t("Verification failed"), "error");
    }
  };

  const remove = async (channel: Channel) => {
    if (!window.confirm(t("Disconnect \"{title}\"?", { title: channel.title }))) return;
    try {
      await adminApi.deleteChannel(channel.id);
      load();
    } catch (err) {
      notify(err instanceof Error ? err.message : t("Delete failed"), "error");
    }
  };

  const channelName = (id: number) => channels?.find((c) => c.id === id)?.title || `#${id}`;

  return (
    <div>
      {toast && <Toast message={toast.message} tone={toast.tone} />}
      <PageHeader
        title={t("Channels")}
        subtitle={t("Posting automation and mandatory subscriptions")}
        actions={
          <button className="btn-primary" onClick={() => open()}>
            {t("+ Connect channel")}
          </button>
        }
      />

      <div className="mb-5 rounded-xl border border-white/[0.06] bg-panel-900/60 px-4 py-3 text-[11px] leading-relaxed text-slate-400">
        {t("Add the bot as an")} <span className="font-semibold text-slate-200">{t("administrator")}</span>{" "}
        {t("of each channel with the “Post messages” permission. Use the channel @username or numeric ID (e.g.")}{" "}
        <code className="text-accent-300">-1001234567890</code>).
      </div>

      <div className="grid gap-3 lg:grid-cols-2">
        {!channels ? (
          <div className="card h-32 animate-pulse" />
        ) : channels.length === 0 ? (
          <div className="card col-span-2 p-8 text-center text-sm text-slate-500">{t("No channels connected yet.")}</div>
        ) : (
          channels.map((channel) => (
            <div key={channel.id} className="card p-4">
              <div className="flex items-start justify-between gap-3">
                <div className="min-w-0">
                  <h3 className="truncate font-display text-sm font-bold text-white">{channel.title}</h3>
                  <p className="truncate text-[11px] text-slate-500">
                    {channel.chat_id} {channel.username ? `· @${channel.username}` : ""}
                  </p>
                </div>
                <StatusBadge status={channel.is_active ? "sent" : "failed"} />
              </div>
              <div className="mt-3 flex flex-wrap gap-1.5 text-[10px]">
                {channel.require_subscription && <span className="badge bg-amber-400/10 text-amber-300">{t("Mandatory")}</span>}
                {channel.auto_post && <span className="badge bg-accent-400/10 text-accent-300">{t("Auto post")}</span>}
              </div>
              <div className="mt-3 flex flex-wrap gap-2">
                <button className="btn-ghost !px-2.5 !py-1.5 !text-[11px]" onClick={() => verify(channel)}>
                  {t("Verify bot rights")}
                </button>
                <button className="btn-ghost !px-2.5 !py-1.5 !text-[11px]" onClick={() => open(channel)}>
                  {t("Edit")}
                </button>
                <button className="btn-danger !px-2.5 !py-1.5 !text-[11px]" onClick={() => remove(channel)}>
                  {t("Remove")}
                </button>
              </div>
            </div>
          ))
        )}
      </div>

      <div className="card mt-6 overflow-hidden">
        <div className="flex items-center justify-between border-b border-white/[0.06] px-5 py-3.5">
          <h2 className="font-display text-sm font-bold text-white">{t("Posting history")}</h2>
          <span className="text-[11px] text-slate-500">{t("{count} recent posts", { count: posts.length })}</span>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full min-w-[760px]">
            <thead className="border-b border-white/[0.06] bg-white/[0.02]">
              <tr>
                <th className="th">{t("Channel")}</th>
                <th className="th">{t("Kind")}</th>
                <th className="th">{t("Status")}</th>
                <th className="th">{t("Scheduled")}</th>
                <th className="th">{t("Sent")}</th>
                <th className="th text-right">{t("Actions")}</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-white/[0.04]">
              {posts.length === 0 ? (
                <EmptyRow colSpan={6} text={t("No channel posts yet.")} />
              ) : (
                posts.map((post) => (
                  <tr key={post.id} className="hover:bg-white/[0.02]">
                    <td className="td">{channelName(post.channel_id)}</td>
                    <td className="td capitalize">{post.kind}</td>
                    <td className="td">
                      <StatusBadge status={post.status} />
                      {post.error && <p className="mt-0.5 max-w-[220px] truncate text-[10px] text-rose-300">{post.error}</p>}
                    </td>
                    <td className="td text-[11px] text-slate-500">{post.scheduled_at ? new Date(post.scheduled_at).toLocaleString() : "—"}</td>
                    <td className="td text-[11px] text-slate-500">{post.sent_at ? new Date(post.sent_at).toLocaleString() : "—"}</td>
                    <td className="td">
                      <div className="flex justify-end gap-2">
                        {(post.status === "scheduled" || post.status === "queued") && (
                          <button
                            className="rounded-lg border border-white/10 px-2.5 py-1 text-[11px] font-semibold text-slate-300 hover:bg-white/5"
                            onClick={async () => {
                              const current = post.scheduled_at ? new Date(post.scheduled_at) : new Date();
                              const local = new Date(current.getTime() - current.getTimezoneOffset() * 60000).toISOString().slice(0, 16);
                              const value = window.prompt(t("New publish time (local):"), local);
                              if (!value) return;
                              const when = new Date(value);
                              if (Number.isNaN(when.getTime())) {
                                notify(t("Invalid date"), "error");
                                return;
                              }
                              try {
                                await adminApi.reschedulePost(post.id, when.toISOString());
                                notify(t("Post rescheduled"));
                                load();
                              } catch (err) {
                                notify(err instanceof Error ? err.message : t("Reschedule failed"), "error");
                              }
                            }}
                          >
                            {t("Reschedule")}
                          </button>
                        )}
                        {(post.status === "scheduled" || post.status === "queued" || post.status === "failed") && (
                          <button
                            className="rounded-lg border border-accent-400/30 px-2.5 py-1 text-[11px] font-semibold text-accent-300 hover:bg-accent-400/10"
                            onClick={async () => {
                              try {
                                await adminApi.publishPost(post.id);
                                notify(t("Post queued for immediate publishing"));
                                load();
                              } catch (err) {
                                notify(err instanceof Error ? err.message : t("Failed"), "error");
                              }
                            }}
                          >
                            {t("Publish now")}
                          </button>
                        )}
                        <button
                          className="rounded-lg border border-rose-500/30 px-2.5 py-1 text-[11px] font-semibold text-rose-300 hover:bg-rose-500/10"
                          onClick={async () => {
                            if (!window.confirm(t("Delete this post? A sent message is removed from the channel."))) return;
                            try {
                              await adminApi.deletePost(post.id);
                              load();
                            } catch (err) {
                              notify(err instanceof Error ? err.message : t("Failed"), "error");
                            }
                          }}
                        >
                          {t("Delete")}
                        </button>
                      </div>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>

      <Modal title={editing ? t("Edit channel") : t("Connect channel")} open={modal} onClose={() => setModal(false)}>
        <div className="space-y-3">
          <div>
            <label className="label">{t("Chat ID or @username *")}</label>
            <input className="input" placeholder="@my_channel or -100…" value={form.chat_id} onChange={(e) => setForm({ ...form, chat_id: e.target.value })} />
          </div>
          <div>
            <label className="label">{t("Title *")}</label>
            <input className="input" value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="label">{t("Username")}</label>
              <input className="input" placeholder="my_channel" value={form.username} onChange={(e) => setForm({ ...form, username: e.target.value })} />
            </div>
            <div>
              <label className="label">{t("Invite link")}</label>
              <input className="input" placeholder="https://t.me/…" value={form.invite_link} onChange={(e) => setForm({ ...form, invite_link: e.target.value })} />
            </div>
          </div>
          <Toggle checked={form.require_subscription} onChange={(v) => setForm({ ...form, require_subscription: v })} label={t("Require subscription for bot access")} />
          <Toggle checked={form.auto_post} onChange={(v) => setForm({ ...form, auto_post: v })} label={t("Auto-post new anime & episodes")} />
          <Toggle checked={form.is_active} onChange={(v) => setForm({ ...form, is_active: v })} label={t("Active")} />
          <div className="flex justify-end gap-2 pt-1">
            <button className="btn-ghost" onClick={() => setModal(false)}>
              {t("Cancel")}
            </button>
            <button className="btn-primary" onClick={save}>
              {t("Save channel")}
            </button>
          </div>
        </div>
      </Modal>
    </div>
  );
}
