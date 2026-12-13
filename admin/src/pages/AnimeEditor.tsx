import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import {
  adminApi,
  type AnimeDetail,
  type Channel,
  type Episode,
  type Genre,
} from "../lib/api";
import { Modal, PageHeader, StatusBadge, Toast, Toggle } from "../components/ui";
import { useI18n } from "../lib/i18n";

// Dubbing (audio) languages are separate from the interface language.
const DUBBING_OPTIONS = [
  { code: "uz", label: "🇺🇿 O‘zbekcha" },
  { code: "ru", label: "🇷🇺 Русский" },
  { code: "ja", label: "🇯🇵 日本語" },
  { code: "en", label: "🇬🇧 English" },
];

type FormState = {
  title: string;
  alt_title: string;
  description: string;
  poster_url: string;
  cover_url: string;
  year: number;
  rating: number;
  episodes_total: number;
  status: string;
  language: string;
  dubbing_languages: string[];
  subtitle_languages: string;
  age_rating: string;
  studio: string;
  legal_source_url: string;
  is_published: boolean;
  auto_post: boolean;
  genre_ids: number[];
};

const emptyForm: FormState = {
  title: "",
  alt_title: "",
  description: "",
  poster_url: "",
  cover_url: "",
  year: new Date().getFullYear(),
  rating: 8,
  episodes_total: 0,
  status: "ongoing",
  language: "Japanese",
  dubbing_languages: ["uz"],
  subtitle_languages: "English",
  age_rating: "",
  studio: "",
  legal_source_url: "",
  is_published: true,
  auto_post: false,
  genre_ids: [],
};

const emptyEpisode = { number: 1, title: "", description: "", video_url: "", thumbnail_url: "", duration: 24, is_published: true, announce: false };

export function AnimeEditorPage() {
  const { t } = useI18n();
  const { id } = useParams();
  const navigate = useNavigate();
  const isNew = !id || id === "new";
  const animeId = isNew ? null : Number(id);

  const [form, setForm] = useState<FormState>(emptyForm);
  const [genres, setGenres] = useState<Genre[]>([]);
  const [channels, setChannels] = useState<Channel[]>([]);
  const [episodes, setEpisodes] = useState<Episode[]>([]);
  const [saving, setSaving] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [toast, setToast] = useState<{ message: string; tone: "ok" | "error" } | null>(null);
  const [episodeModal, setEpisodeModal] = useState(false);
  const [editingEpisode, setEditingEpisode] = useState<Episode | null>(null);
  const [episodeForm, setEpisodeForm] = useState({ ...emptyEpisode });
  const [publishModal, setPublishModal] = useState(false);
  const [publishChannels, setPublishChannels] = useState<number[]>([]);
  const [publishAt, setPublishAt] = useState("");

  const notify = (message: string, tone: "ok" | "error" = "ok") => {
    setToast({ message, tone });
    window.setTimeout(() => setToast(null), 3200);
  };

  useEffect(() => {
    adminApi.genres().then(setGenres).catch(() => undefined);
    adminApi.channels().then(setChannels).catch(() => undefined);
  }, []);

  const loadEpisodes = async (animeId: number) => {
    try {
      setEpisodes(await adminApi.episodes(animeId));
    } catch {
      setEpisodes([]);
    }
  };

  useEffect(() => {
    if (!animeId) return;
    adminApi
      .anime(animeId)
      .then((a: AnimeDetail) => {
        setForm({
          title: a.title,
          alt_title: a.alt_title || "",
          description: a.description,
          poster_url: a.poster_url || "",
          cover_url: a.cover_url || "",
          year: a.year,
          rating: a.rating,
          episodes_total: a.episodes_total,
          status: a.status,
          language: a.language,
          dubbing_languages: a.dubbing_languages || [],
          subtitle_languages: a.subtitle_languages.join(", "),
          age_rating: a.age_rating || "",
          studio: a.studio || "",
          legal_source_url: a.legal_source_url || "",
          is_published: true,
          auto_post: false,
          genre_ids: a.genres.map((g) => g.id),
        });
        setEpisodes(a.episodes);
      })
      .catch((err) => notify(err.message, "error"));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [animeId]);

  const set = <K extends keyof FormState>(key: K, value: FormState[K]) => setForm((f) => ({ ...f, [key]: value }));

  const toggleDubbing = (code: string) =>
    set(
      "dubbing_languages",
      form.dubbing_languages.includes(code)
        ? form.dubbing_languages.filter((c) => c !== code)
        : [...form.dubbing_languages, code],
    );

  const upload = async (file: File | undefined, field: "poster_url" | "cover_url") => {
    if (!file) return;
    setUploading(true);
    try {
      const data = await adminApi.upload(file);
      set(field, data.url);
      notify(t("Image uploaded"));
    } catch (err) {
      notify(err instanceof Error ? err.message : t("Upload failed"), "error");
    } finally {
      setUploading(false);
    }
  };

  const save = async () => {
    if (!form.title.trim()) {
      notify(t("Title is required"), "error");
      return;
    }
    setSaving(true);
    const payload = {
      ...form,
      poster_url: form.poster_url || null,
      cover_url: form.cover_url || form.poster_url || null,
      alt_title: form.alt_title || null,
      age_rating: form.age_rating || null,
      studio: form.studio || null,
      legal_source_url: form.legal_source_url || null,
      subtitle_languages: form.subtitle_languages.split(",").map((s) => s.trim()).filter(Boolean),
    };
    try {
      if (isNew) {
        const created = await adminApi.createAnime(payload);
        notify(t("Anime created"));
        navigate(`/anime/${created.id}`, { replace: true });
      } else {
        await adminApi.updateAnime(animeId as number, payload);
        notify(t("Changes saved"));
      }
    } catch (err) {
      notify(err instanceof Error ? err.message : t("Save failed"), "error");
    } finally {
      setSaving(false);
    }
  };

  const openEpisode = (episode?: Episode) => {
    setEditingEpisode(episode || null);
    setEpisodeForm(
      episode
        ? {
            number: episode.number,
            title: episode.title,
            description: episode.description || "",
            video_url: episode.video_url || "",
            thumbnail_url: episode.thumbnail_url || "",
            duration: episode.duration,
            is_published: episode.is_published,
            announce: false,
          }
        : { ...emptyEpisode, number: episodes.length + 1 },
    );
    setEpisodeModal(true);
  };

  const saveEpisode = async () => {
    if (!animeId) {
      notify(t("Save the anime first to add episodes."), "error");
      return;
    }
    if (!episodeForm.title.trim()) {
      notify(t("Episode title is required"), "error");
      return;
    }
    try {
      const payload = {
        ...episodeForm,
        description: episodeForm.description || null,
        video_url: episodeForm.video_url || null,
        thumbnail_url: episodeForm.thumbnail_url || null,
      };
      if (editingEpisode) await adminApi.updateEpisode(editingEpisode.id, payload);
      else await adminApi.createEpisode(animeId, payload);
      setEpisodeModal(false);
      await loadEpisodes(animeId);
      notify(editingEpisode ? t("Episode updated") : t("Episode added"));
    } catch (err) {
      notify(err instanceof Error ? err.message : t("Episode save failed"), "error");
    }
  };

  const removeEpisode = async (episode: Episode) => {
    if (!window.confirm(t("Delete episode {number}?", { number: episode.number }))) return;
    try {
      await adminApi.deleteEpisode(episode.id);
      if (animeId) await loadEpisodes(animeId);
    } catch (err) {
      notify(err instanceof Error ? err.message : t("Delete failed"), "error");
    }
  };

  const announce = async (episode: Episode) => {
    try {
      await adminApi.announceEpisode(episode.id);
      notify(t("Announcement queued for auto-post channels"));
    } catch (err) {
      notify(err instanceof Error ? err.message : t("Announce failed"), "error");
    }
  };

  const publish = async () => {
    if (!animeId) return;
    if (publishChannels.length === 0) {
      notify(t("Choose at least one channel"), "error");
      return;
    }
    try {
      const posts = await adminApi.publishAnime(
        animeId,
        publishChannels,
        publishAt ? new Date(publishAt).toISOString() : null,
      );
      setPublishModal(false);
      notify(posts.length ? t("{count} posts queued", { count: posts.length }) : t("No new posts — duplicates were skipped"));
    } catch (err) {
      notify(err instanceof Error ? err.message : t("Publishing failed"), "error");
    }
  };

  return (
    <div className="pb-10">
      {toast && <Toast message={toast.message} tone={toast.tone} />}
      <PageHeader
        title={isNew ? t("Add anime") : t("Edit anime")}
        subtitle={isNew ? t("Create a new catalog entry") : form.title}
        actions={
          <>
            <Link to="/anime" className="btn-ghost">
              {t("Back")}
            </Link>
            {!isNew && (
              <button className="btn-ghost" onClick={() => setPublishModal(true)}>
                {t("📡 Publish to channels")}
              </button>
            )}
            <button className="btn-primary" onClick={save} disabled={saving}>
              {saving ? t("Saving…") : isNew ? t("Create anime") : t("Save changes")}
            </button>
          </>
        }
      />

      <div className="grid gap-4 xl:grid-cols-[1fr_320px]">
        <div className="space-y-4">
          <div className="card p-5">
            <h2 className="mb-4 font-display text-sm font-bold text-white">{t("Basic information")}</h2>
            <div className="grid gap-4 sm:grid-cols-2">
              <div className="sm:col-span-2">
                <label className="label">{t("Title *")}</label>
                <input className="input" value={form.title} onChange={(e) => set("title", e.target.value)} />
              </div>
              <div>
                <label className="label">{t("Alternative title")}</label>
                <input className="input" value={form.alt_title} onChange={(e) => set("alt_title", e.target.value)} />
              </div>
              <div>
                <label className="label">{t("Studio")}</label>
                <input className="input" value={form.studio} onChange={(e) => set("studio", e.target.value)} />
              </div>
              <div className="sm:col-span-2">
                <label className="label">{t("Description")}</label>
                <textarea rows={4} className="input resize-y" value={form.description} onChange={(e) => set("description", e.target.value)} />
              </div>
              <div>
                <label className="label">{t("Release year")}</label>
                <input type="number" className="input" value={form.year} onChange={(e) => set("year", Number(e.target.value))} />
              </div>
              <div>
                <label className="label">{t("Rating (0–10)")}</label>
                <input type="number" step="0.1" min="0" max="10" className="input" value={form.rating} onChange={(e) => set("rating", Number(e.target.value))} />
              </div>
              <div>
                <label className="label">{t("Total episodes")}</label>
                <input type="number" className="input" value={form.episodes_total} onChange={(e) => set("episodes_total", Number(e.target.value))} />
              </div>
              <div>
                <label className="label">{t("Status ")}</label>
                <select className="input" value={form.status} onChange={(e) => set("status", e.target.value)}>
                  <option value="ongoing">{t("Ongoing")}</option>
                  <option value="completed">{t("Completed")}</option>
                  <option value="upcoming">{t("Upcoming")}</option>
                </select>
              </div>
              <div>
                <label className="label">{t("Original audio language")}</label>
                <select className="input" value={form.language} onChange={(e) => set("language", e.target.value)}>
                  <option value="Japanese">Japanese</option>
                  <option value="Uzbek">Uzbek</option>
                  <option value="Russian">Russian</option>
                  <option value="English">English</option>
                </select>
              </div>
              <div>
                <label className="label">{t("Age rating")}</label>
                <input className="input" placeholder="13+" value={form.age_rating} onChange={(e) => set("age_rating", e.target.value)} />
              </div>
              <div className="sm:col-span-2">
                <label className="label">{t("Dubbing languages")}</label>
                <div className="flex flex-wrap gap-1.5">
                  {DUBBING_OPTIONS.map((option) => {
                    const checked = form.dubbing_languages.includes(option.code);
                    return (
                      <button
                        key={option.code}
                        type="button"
                        onClick={() => toggleDubbing(option.code)}
                        aria-pressed={checked}
                        className={`rounded-lg border px-2.5 py-1.5 text-[11px] font-semibold transition ${
                          checked
                            ? "border-accent-400/50 bg-accent-400/10 text-accent-300"
                            : "border-white/[0.07] text-slate-400 hover:bg-white/5"
                        }`}
                      >
                        {option.label}
                      </button>
                    );
                  })}
                </div>
                <p className="mt-1 text-[10px] text-slate-500">{t("Dubbing hint")}</p>
              </div>
              <div>
                <label className="label">{t("Subtitle languages (comma separated)")}</label>
                <input className="input" value={form.subtitle_languages} onChange={(e) => set("subtitle_languages", e.target.value)} />
              </div>
              <div>
                <label className="label">{t("Legal source URL")}</label>
                <input className="input" placeholder="https://licensed-provider.example/watch" value={form.legal_source_url} onChange={(e) => set("legal_source_url", e.target.value)} />
                <p className="mt-1 text-[10px] text-slate-500">{t("Only link to legally licensed sources.")}</p>
              </div>
            </div>
          </div>

          <div className="card p-5">
            <div className="mb-4 flex items-center justify-between">
              <h2 className="font-display text-sm font-bold text-white">{t("Episodes")}</h2>
              <button className="btn-ghost !px-3 !py-1.5 !text-xs" onClick={() => openEpisode()}>
                {t("+ Add episode")}
              </button>
            </div>
            {!animeId ? (
              <p className="rounded-xl border border-white/[0.06] bg-panel-950/40 px-4 py-6 text-center text-xs text-slate-500">
                {t("Save the anime first to add episodes.")}
              </p>
            ) : episodes.length === 0 ? (
              <p className="rounded-xl border border-white/[0.06] bg-panel-950/40 px-4 py-6 text-center text-xs text-slate-500">
                {t("No episodes yet.")}
              </p>
            ) : (
              <div className="divide-y divide-white/[0.05]">
                {episodes.map((ep) => (
                  <div key={ep.id} className="flex items-center gap-3 py-2.5">
                    <span className="grid h-8 w-8 shrink-0 place-items-center rounded-lg bg-white/[0.06] text-xs font-bold text-slate-300">
                      {ep.number}
                    </span>
                    <div className="min-w-0 flex-1">
                      <p className="truncate text-xs font-semibold text-slate-200">{ep.title}</p>
                      <p className="text-[10px] text-slate-500">
                        {ep.duration} min · {ep.is_published ? t("Published") : t("Hidden")}{" "}
                        {ep.has_telegram_video ? t("· Telegram video") : ep.video_url ? t("· link") : ""}
                      </p>
                    </div>
                    <button onClick={() => announce(ep)} className="rounded-lg border border-white/10 px-2 py-1 text-[10px] font-semibold text-slate-300 hover:bg-white/5">
                      {t("Announce")}
                    </button>
                    <button onClick={() => openEpisode(ep)} className="rounded-lg border border-white/10 px-2 py-1 text-[10px] font-semibold text-slate-300 hover:bg-white/5">
                      {t("Edit")}
                    </button>
                    <button onClick={() => removeEpisode(ep)} className="rounded-lg border border-rose-500/30 px-2 py-1 text-[10px] font-semibold text-rose-300 hover:bg-rose-500/10">
                      {t("Del")}
                    </button>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>

        <div className="space-y-4">
          <div className="card p-5">
            <h2 className="mb-3 font-display text-sm font-bold text-white">{t("Poster")}</h2>
            <div className="aspect-[3/4] overflow-hidden rounded-xl border border-white/[0.08] bg-panel-950">
              {form.poster_url ? (
                <img src={form.poster_url} alt="Poster" className="h-full w-full object-cover" />
              ) : (
                <div className="grid h-full place-items-center text-3xl text-slate-600">🖼</div>
              )}
            </div>
            <label className="btn-ghost mt-3 w-full cursor-pointer !py-2 !text-xs">
              {uploading ? t("Uploading…") : t("Upload poster")}
              <input type="file" accept="image/png,image/jpeg,image/webp,image/gif" className="hidden" onChange={(e) => upload(e.target.files?.[0], "poster_url")} />
            </label>
            <input
              className="input mt-2 !text-xs"
              placeholder={t("…or paste an image URL")}
              value={form.poster_url}
              onChange={(e) => set("poster_url", e.target.value)}
            />
            <label className="label mt-3">{t("Cover (wide)")}</label>
            <input
              className="input !text-xs"
              placeholder={t("Cover image URL (optional)")}
              value={form.cover_url}
              onChange={(e) => set("cover_url", e.target.value)}
            />
          </div>

          <div className="card p-5">
            <h2 className="mb-3 font-display text-sm font-bold text-white">{t("Genres")}</h2>
            <div className="grid grid-cols-2 gap-1.5">
              {genres.map((genre) => {
                const checked = form.genre_ids.includes(genre.id);
                return (
                  <button
                    key={genre.id}
                    type="button"
                    onClick={() =>
                      set("genre_ids", checked ? form.genre_ids.filter((g) => g !== genre.id) : [...form.genre_ids, genre.id])
                    }
                    className={`rounded-lg border px-2 py-1.5 text-[11px] font-medium transition ${
                      checked ? "border-accent-400/50 bg-accent-400/10 text-accent-300" : "border-white/[0.07] text-slate-400 hover:bg-white/5"
                    }`}
                  >
                    {genre.emoji} {genre.name}
                  </button>
                );
              })}
            </div>
          </div>

          <div className="card space-y-2 p-4">
            <Toggle checked={form.is_published} onChange={(v) => set("is_published", v)} label={t("Published in Mini App")} />
            {isNew && <Toggle checked={form.auto_post} onChange={(v) => set("auto_post", v)} label={t("Auto-post to channels")} />}
          </div>
        </div>
      </div>

      <Modal title={editingEpisode ? t("Edit episode {number}", { number: editingEpisode.number }) : t("Add episode")} open={episodeModal} onClose={() => setEpisodeModal(false)}>
        <div className="space-y-3">
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="label">{t("Number")}</label>
              <input type="number" min={0} className="input" value={episodeForm.number} onChange={(e) => setEpisodeForm({ ...episodeForm, number: Number(e.target.value) })} />
            </div>
            <div>
              <label className="label">{t("Duration (min)")}</label>
              <input type="number" className="input" value={episodeForm.duration} onChange={(e) => setEpisodeForm({ ...episodeForm, duration: Number(e.target.value) })} />
            </div>
          </div>
          <div>
            <label className="label">{t("Title *")}</label>
            <input className="input" value={episodeForm.title} onChange={(e) => setEpisodeForm({ ...episodeForm, title: e.target.value })} />
          </div>
          <div>
            <label className="label">{t("Description")}</label>
            <textarea rows={3} className="input" value={episodeForm.description} onChange={(e) => setEpisodeForm({ ...episodeForm, description: e.target.value })} />
          </div>
          <div>
            <label className="label">{t("Video link (licensed)")}</label>
            <input className="input" placeholder="https://…" value={episodeForm.video_url} onChange={(e) => setEpisodeForm({ ...episodeForm, video_url: e.target.value })} />
          </div>
          <div>
            <label className="label">{t("Thumbnail URL")}</label>
            <input className="input" value={episodeForm.thumbnail_url} onChange={(e) => setEpisodeForm({ ...episodeForm, thumbnail_url: e.target.value })} />
          </div>
          <Toggle checked={episodeForm.is_published} onChange={(v) => setEpisodeForm({ ...episodeForm, is_published: v })} label={t("Published")} />
          {!editingEpisode && (
            <Toggle checked={episodeForm.announce} onChange={(v) => setEpisodeForm({ ...episodeForm, announce: v })} label={t("Announce to channels & notifications")} />
          )}
          <div className="flex justify-end gap-2 pt-1">
            <button className="btn-ghost" onClick={() => setEpisodeModal(false)}>
              {t("Cancel")}
            </button>
            <button className="btn-primary" onClick={saveEpisode}>
              {t("Save episode")}
            </button>
          </div>
        </div>
      </Modal>

      <Modal title={t("Publish to Telegram channels")} open={publishModal} onClose={() => setPublishModal(false)}>
        <div className="space-y-3">
          {channels.length === 0 ? (
            <p className="rounded-xl border border-amber-400/20 bg-amber-400/5 px-3 py-2.5 text-xs text-amber-200">
              {t("No channels connected yet. Add one on the Channels page first.")}
            </p>
          ) : (
            <div className="space-y-1.5">
              {channels.map((channel) => (
                <label key={channel.id} className="flex cursor-pointer items-center gap-3 rounded-xl border border-white/[0.06] px-3 py-2.5">
                  <input
                    type="checkbox"
                    checked={publishChannels.includes(channel.id)}
                    onChange={(e) =>
                      setPublishChannels((prev) => (e.target.checked ? [...prev, channel.id] : prev.filter((c) => c !== channel.id)))
                    }
                    className="h-4 w-4 accent-cyan-400"
                  />
                  <span className="flex-1 text-xs font-medium text-slate-200">{channel.title}</span>
                  <StatusBadge status={channel.auto_post ? "scheduled" : "pending"} />
                </label>
              ))}
            </div>
          )}
          <div>
            <label className="label">{t("Schedule (optional)")}</label>
            <input type="datetime-local" className="input" value={publishAt} onChange={(e) => setPublishAt(e.target.value)} />
            <p className="mt-1 text-[10px] text-slate-500">{t("Leave empty to publish now.")}</p>
          </div>
          <div className="flex justify-end gap-2">
            <button className="btn-ghost" onClick={() => setPublishModal(false)}>
              {t("Cancel")}
            </button>
            <button className="btn-primary" onClick={publish} disabled={channels.length === 0}>
              {t("Queue posts")}
            </button>
          </div>
        </div>
      </Modal>
    </div>
  );
}
