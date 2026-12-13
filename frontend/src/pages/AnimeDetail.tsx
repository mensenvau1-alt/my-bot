import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { endpoints, ApiError, type AnimeDetail, type Episode } from "../lib/api";
import { ErrorState, EmptyState, StatusDot } from "../components/ui";
import { ChevronLeftIcon, HeartIcon, PlayIcon, ShareIcon, StarIcon } from "../components/Icons";
import { notify, openLink, shareLink } from "../lib/telegram";
import { useI18n } from "../lib/i18n";

const DUBBING_LABELS: Record<string, string> = {
  uz: "🇺🇿 O‘zbekcha",
  ru: "🇷🇺 Русский",
  ja: "🇯🇵 日本語",
  en: "🇬🇧 English",
};

export function AnimeDetailPage() {
  const { slug = "" } = useParams();
  const navigate = useNavigate();
  const { t } = useI18n();
  const [anime, setAnime] = useState<AnimeDetail | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [favorite, setFavorite] = useState(false);
  const [busy, setBusy] = useState(false);
  const [expanded, setExpanded] = useState(false);
  const [openEpisode, setOpenEpisode] = useState<number | null>(null);
  const [toast, setToast] = useState<string | null>(null);

  useEffect(() => {
    setAnime(null);
    setError(null);
    endpoints
      .anime(slug)
      .then((data) => {
        setAnime(data);
        setFavorite(data.is_favorite);
      })
      .catch((err) => setError(err instanceof Error ? err.message : t("Could not load this anime")));
  }, [slug, t]);

  const showToast = (message: string) => {
    setToast(message);
    window.setTimeout(() => setToast(null), 2200);
  };

  const toggleFavorite = async () => {
    if (!anime || busy) return;
    setBusy(true);
    const next = !favorite;
    setFavorite(next);
    try {
      if (next) await endpoints.addFavorite(anime.id);
      else await endpoints.removeFavorite(anime.id);
      notify("success");
      showToast(next ? t("Added to favorites ♥") : t("Removed from favorites"));
    } catch (err) {
      setFavorite(!next);
      if (err instanceof ApiError && err.status === 401) showToast(t("Sign in again to save favorites"));
      else showToast(t("Could not update favorites"));
    } finally {
      setBusy(false);
    }
  };

  const play = (episode: Episode) => {
    setOpenEpisode((id) => (id === episode.id ? null : episode.id));
    // Telegram-hosted videos open in the bot, which sends the file by its file_id.
    const target = episode.video_url || episode.telegram_link || anime?.legal_source_url;
    if (target) openLink(target);
    else showToast(t("This episode has no video yet. It will be added soon."));
  };

  if (error) {
    return (
      <div className="space-y-4">
        <button className="btn-ghost" onClick={() => navigate(-1)}>
          <ChevronLeftIcon /> {t("Back")}
        </button>
        <ErrorState message={error} onRetry={() => window.location.reload()} />
      </div>
    );
  }

  if (!anime) {
    return (
      <div className="space-y-4">
        <div className="skeleton aspect-[16/10] w-full rounded-[28px]" />
        <div className="skeleton h-6 w-2/3" />
        <div className="skeleton h-3 w-1/3" />
        <div className="skeleton h-24 w-full rounded-2xl" />
      </div>
    );
  }

  const genres = anime.genres;

  return (
    <div className="space-y-5 pb-4">
      {toast && (
        <div className="fixed inset-x-0 top-20 z-50 mx-auto w-fit max-w-[90%] rounded-full border border-white/10 bg-ink-800/95 px-4 py-2 text-xs font-medium text-white shadow-glow animate-fade-up">
          {toast}
        </div>
      )}
      <div className="flex items-center justify-between">
        <button
          onClick={() => navigate(-1)}
          className="grid h-9 w-9 place-items-center rounded-full border border-white/10 bg-white/[0.05]"
          aria-label={t("Back")}
        >
          <ChevronLeftIcon />
        </button>
        <div className="flex gap-2">
          <button
            onClick={toggleFavorite}
            disabled={busy}
            aria-label={t("Save")}
            className={`grid h-9 w-9 place-items-center rounded-full border transition active:scale-90 ${
              favorite ? "border-bloom-500/60 bg-bloom-500/20 text-bloom-300" : "border-white/10 bg-white/[0.05] text-white/70"
            }`}
          >
            <HeartIcon className="h-[18px] w-[18px]" filled={favorite} />
          </button>
          <button
            onClick={() =>
              shareLink(`${window.location.origin}/anime/${anime.slug}`, t("Watch {title} on AniVerse", { title: anime.title }))
            }
            className="grid h-9 w-9 place-items-center rounded-full border border-white/10 bg-white/[0.05] text-white/70 active:scale-90"
            aria-label={t("Share")}
          >
            <ShareIcon className="h-[18px] w-[18px]" />
          </button>
        </div>
      </div>

      <div className="relative overflow-hidden rounded-[28px] border border-white/[0.07]">
        {(anime.cover_url || anime.poster_url) && (
          <img src={(anime.cover_url || anime.poster_url) as string} alt="" className="h-52 w-full object-cover" />
        )}
        <div className="absolute inset-0 bg-gradient-to-t from-ink-950 via-ink-950/40 to-transparent" />
        <div className="relative -mt-16 flex items-end gap-3 px-4 pb-4">
          <div className="h-[132px] w-[94px] shrink-0 overflow-hidden rounded-2xl border border-white/10 shadow-card">
            {anime.poster_url ? (
              <img src={anime.poster_url} alt={anime.title} className="h-full w-full object-cover" />
            ) : (
              <div className="grid h-full place-items-center bg-ink-700 text-2xl">🎬</div>
            )}
          </div>
          <div className="min-w-0 pb-1">
            <h1 className="font-display text-[22px] font-extrabold leading-tight">{anime.title}</h1>
            {anime.alt_title && <p className="mt-0.5 truncate text-xs text-white/45">{anime.alt_title}</p>}
            <div className="mt-2 flex flex-wrap items-center gap-x-2.5 gap-y-1 text-[11px] font-medium text-white/60">
              <span className="flex items-center gap-1 rounded-full bg-bloom-500/20 px-2 py-0.5 font-bold text-bloom-300">
                <StarIcon className="h-3 w-3" /> {anime.rating.toFixed(1)}
              </span>
              <span>{anime.year}</span>
              <span>•</span>
              <span>{t("{count} episodes", { count: anime.episodes_total })}</span>
              <span>•</span>
              <StatusDot status={anime.status} />
            </div>
          </div>
        </div>
      </div>

      <div className="flex gap-2">
        <button
          className="btn-primary flex-1"
          onClick={() => {
            const first = anime.episodes.find((e) => e.is_published) || anime.episodes[0];
            if (first) play(first);
            else showToast(t("Episodes will be added soon."));
          }}
        >
          <PlayIcon className="h-4 w-4" />
          {anime.episodes.some((e) => e.video_url || e.telegram_link) ? t("Start watching") : t("View episodes")}
        </button>
        <button className="btn-ghost" onClick={toggleFavorite} aria-label={t("Save")}>
          <HeartIcon className="h-4 w-4" filled={favorite} />
          {favorite ? t("Saved") : t("Save")}
        </button>
      </div>

      <div className="flex flex-wrap gap-1.5">
        {genres.map((g) => (
          <Link key={g.id} to={`/catalog?genre=${g.slug}`} className="chip">
            {g.emoji || "🎭"} {g.name}
          </Link>
        ))}
      </div>

      <section>
        <h2 className="mb-1.5 font-display text-sm font-bold text-white/85">{t("Synopsis")}</h2>
        <p className={`text-[13px] leading-relaxed text-white/55 ${expanded ? "" : "line-clamp-3"}`}>{anime.description}</p>
        {anime.description.length > 160 && (
          <button onClick={() => setExpanded((v) => !v)} className="mt-1 text-xs font-semibold text-bloom-300">
            {expanded ? t("Show less") : t("Read more")}
          </button>
        )}
      </section>

      <section className="card grid grid-cols-2 gap-3 px-4 py-3.5 text-xs">
        <div>
          <p className="text-white/35">{t("Studio")}</p>
          <p className="mt-0.5 font-semibold text-white/85">{anime.studio || "—"}</p>
        </div>
        <div>
          <p className="text-white/35">{t("Dubbing")}</p>
          <p className="mt-0.5 font-semibold text-white/85">
            {anime.dubbing_languages.map((code) => DUBBING_LABELS[code] || code).join(", ") || "—"}
          </p>
        </div>
        <div>
          <p className="text-white/35">{t("Language")}</p>
          <p className="mt-0.5 font-semibold text-white/85">{anime.language}</p>
        </div>
        <div>
          <p className="text-white/35">{t("Age rating")}</p>
          <p className="mt-0.5 font-semibold text-white/85">{anime.age_rating || "—"}</p>
        </div>
        <div>
          <p className="text-white/35">{t("Subtitles")}</p>
          <p className="mt-0.5 font-semibold text-white/85">{anime.subtitle_languages.join(", ") || "—"}</p>
        </div>
        <div>
          <p className="text-white/35">{t("Views")}</p>
          <p className="mt-0.5 font-semibold text-white/85">{anime.views_count.toLocaleString()}</p>
        </div>
      </section>

      <section>
        <h2 className="mb-2 font-display text-sm font-bold text-white/85">
          {t("Episodes")} <span className="text-white/35">({anime.episodes.length})</span>
        </h2>
        {anime.episodes.length === 0 ? (
          <EmptyState
            icon="📺"
            title={t("No episodes yet")}
            text={t("Episodes will appear here once they are uploaded.")}
          />
        ) : (
          <div className="space-y-1.5">
            {anime.episodes.map((ep) => (
              <div key={ep.id} className="overflow-hidden rounded-2xl border border-white/[0.06] bg-ink-800/60">
                <button
                  onClick={() => play(ep)}
                  className="flex w-full items-center gap-3 px-3 py-3 text-left active:bg-white/[0.03]"
                >
                  <div className="relative h-12 w-20 shrink-0 overflow-hidden rounded-lg bg-ink-700">
                    {ep.thumbnail_url || anime.poster_url ? (
                      <img src={(ep.thumbnail_url || anime.poster_url) as string} alt="" className="h-full w-full object-cover" />
                    ) : (
                      <div className="grid h-full place-items-center text-white/30">
                        <PlayIcon className="h-4 w-4" />
                      </div>
                    )}
                    <div className="absolute inset-0 grid place-items-center bg-black/25">
                      <PlayIcon className="h-4 w-4 drop-shadow" />
                    </div>
                  </div>
                  <div className="min-w-0 flex-1">
                    <p className="text-[13px] font-semibold text-white/90">
                      {ep.number}. {ep.title}
                    </p>
                    <p className="mt-0.5 flex items-center gap-1.5 text-[11px] text-white/40">
                      <span>
                        {ep.duration} min{ep.air_date ? ` • ${new Date(ep.air_date).toLocaleDateString()}` : ""}
                        {!ep.is_published ? ` • ${t("Soon")}` : ""}
                      </span>
                      {ep.has_telegram_video && (
                        <span className="rounded-full bg-sky-400/10 px-1.5 py-0.5 text-[9px] font-bold uppercase tracking-wide text-sky-300">
                          Telegram
                        </span>
                      )}
                    </p>
                  </div>
                </button>
                {openEpisode === ep.id && ep.description && (
                  <p className="border-t border-white/[0.05] px-3 py-2.5 text-xs leading-relaxed text-white/50 animate-fade-in">
                    {ep.description}
                  </p>
                )}
              </div>
            ))}
          </div>
        )}
        <p className="mt-3 text-center text-[10px] leading-relaxed text-white/25">
          {t("Streams and download links come from legally licensed sources only.")}
        </p>
      </section>
    </div>
  );
}
