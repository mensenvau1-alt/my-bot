import { Link } from "react-router-dom";
import type { AnimeCard } from "../lib/api";
import { useI18n } from "../lib/i18n";

export function PosterCard({ anime, index = 0, wide = false }: { anime: AnimeCard; index?: number; wide?: boolean }) {
  const { t } = useI18n();
  return (
    <Link
      to={`/anime/${anime.slug}`}
      className={`group block animate-fade-up ${wide ? "w-full" : "w-[132px] shrink-0"}`}
      style={{ animationDelay: `${Math.min(index, 8) * 45}ms` }}
    >
      <div className="relative aspect-[3/4] overflow-hidden rounded-2xl border border-white/[0.06] bg-ink-800 shadow-card">
        {anime.poster_url ? (
          <img
            src={anime.poster_url}
            alt={anime.title}
            loading="lazy"
            className="h-full w-full object-cover transition duration-500 group-hover:scale-[1.06] group-active:scale-[1.02]"
          />
        ) : (
          <div className="flex h-full w-full items-center justify-center bg-gradient-to-br from-iris-600/40 to-bloom-600/30 text-3xl">🎬</div>
        )}
        <div className="absolute inset-0 bg-gradient-to-t from-ink-950/90 via-transparent to-transparent" />
        <div className="absolute left-2 top-2 flex items-center gap-1 rounded-full bg-ink-950/75 px-2 py-1 text-[11px] font-semibold text-bloom-300 backdrop-blur">
          <span className="text-[10px]">★</span>
          {anime.rating.toFixed(1)}
        </div>
        {anime.is_favorite && (
          <div className="absolute right-2 top-2 rounded-full bg-bloom-500/90 px-1.5 py-1 text-[10px]">♥</div>
        )}
        <div className="absolute bottom-2 left-2 right-2 flex items-center justify-between text-[10px] font-medium text-white/70">
          <span>{anime.year}</span>
          <span className="rounded-full bg-white/10 px-1.5 py-0.5 capitalize">{anime.status}</span>
        </div>
      </div>
      <h3 className="mt-2 line-clamp-2 text-[13px] font-semibold leading-tight text-white/90 group-hover:text-white">
        {anime.title}
      </h3>
      <p className="mt-0.5 truncate text-[11px] text-white/45">
        {anime.genres.slice(0, 2).map((g) => g.name).join(" • ") || t("Anime")}
      </p>
    </Link>
  );
}

export function PosterWide({ anime }: { anime: AnimeCard }) {
  const { t } = useI18n();
  return (
    <Link to={`/anime/${anime.slug}`} className="group flex items-center gap-3 rounded-2xl p-2 transition hover:bg-white/[0.04]">
      <div className="relative h-[92px] w-[66px] shrink-0 overflow-hidden rounded-xl border border-white/[0.06] bg-ink-800">
        {anime.poster_url ? (
          <img src={anime.poster_url} alt={anime.title} loading="lazy" className="h-full w-full object-cover" />
        ) : (
          <div className="flex h-full items-center justify-center text-xl">🎬</div>
        )}
      </div>
      <div className="min-w-0 flex-1">
        <h3 className="truncate text-sm font-semibold text-white/90 group-hover:text-white">{anime.title}</h3>
        <p className="mt-0.5 truncate text-xs text-white/45">{anime.alt_title || anime.title}</p>
        <div className="mt-1.5 flex flex-wrap items-center gap-1.5 text-[10px] text-white/55">
          <span className="rounded-full bg-bloom-500/15 px-2 py-0.5 font-semibold text-bloom-300">★ {anime.rating.toFixed(1)}</span>
          <span className="rounded-full bg-white/[0.06] px-2 py-0.5">{anime.year}</span>
          <span className="rounded-full bg-white/[0.06] px-2 py-0.5">
            {t("{count} ep", { count: anime.episodes_total })}
          </span>
        </div>
      </div>
      <span className="text-white/25">›</span>
    </Link>
  );
}
