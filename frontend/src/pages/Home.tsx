import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { endpoints, type AnimeCard, type AnimeDetail, type GenreWithCount } from "../lib/api";
import { CardSkeleton, ErrorState, SectionHeader } from "../components/ui";
import { PosterCard } from "../components/PosterCard";
import { PlayIcon, StarIcon } from "../components/Icons";
import { useI18n } from "../lib/i18n";

type Feed = {
  featured: AnimeDetail[];
  trending: AnimeCard[];
  new_releases: AnimeCard[];
  continue_watching: AnimeCard[];
  genres: GenreWithCount[];
};

function Rail({ items }: { items: AnimeCard[] }) {
  return (
    <div className="no-scrollbar -mx-5 flex gap-3 overflow-x-auto px-5 pb-1">
      {items.map((anime, i) => (
        <PosterCard key={anime.id} anime={anime} index={i} />
      ))}
    </div>
  );
}

export function HomePage() {
  const { t } = useI18n();
  const [feed, setFeed] = useState<Feed | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [hero, setHero] = useState(0);

  const load = () => {
    setError(null);
    endpoints
      .home()
      .then(setFeed)
      .catch((err) => setError(err.message));
  };

  useEffect(load, []);

  useEffect(() => {
    if (!feed || feed.featured.length < 2) return;
    const timer = setInterval(() => setHero((i) => (i + 1) % feed.featured.length), 6500);
    return () => clearInterval(timer);
  }, [feed]);

  if (error) return <ErrorState message={error} onRetry={load} />;
  if (!feed) {
    return (
      <div className="space-y-6">
        <div className="skeleton aspect-[16/11] w-full rounded-[28px]" />
        <CardSkeleton />
        <CardSkeleton />
      </div>
    );
  }

  const active = feed.featured[hero];

  return (
    <div className="space-y-8">
      {active && (
        <section className="relative animate-fade-in">
          <Link to={`/anime/${active.slug}`} className="block">
            <div className="relative aspect-[4/5] w-full overflow-hidden rounded-[28px] border border-white/[0.07] shadow-card sm:aspect-[16/11]">
              {active.cover_url || active.poster_url ? (
                <img
                  key={active.id}
                  src={(active.cover_url || active.poster_url) as string}
                  alt={active.title}
                  className="h-full w-full animate-fade-in object-cover transition duration-700"
                />
              ) : (
                <div className="h-full w-full bg-gradient-to-br from-iris-600/40 to-bloom-600/30" />
              )}
              <div className="absolute inset-0 bg-gradient-to-t from-ink-950 via-ink-950/40 to-transparent" />
              <div className="absolute left-4 top-4 flex items-center gap-1.5 rounded-full bg-ink-950/60 px-2.5 py-1 text-[10px] font-bold uppercase tracking-widest text-bloom-300 backdrop-blur">
                <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-bloom-500" /> {t("Featured")}
              </div>
              <div className="absolute inset-x-4 bottom-4">
                <div className="mb-2 flex items-center gap-2 text-[11px] font-semibold text-white/70">
                  <span className="flex items-center gap-1 rounded-full bg-bloom-500/20 px-2 py-0.5 text-bloom-300">
                    <StarIcon className="h-3 w-3" /> {active.rating.toFixed(1)}
                  </span>
                  <span>{active.year}</span>
                  <span>•</span>
                  <span className="capitalize">{active.status}</span>
                  <span>•</span>
                  <span>{t("{count} ep", { count: active.episodes_total })}</span>
                </div>
                <h1 className="font-display text-[26px] font-extrabold leading-[1.05] tracking-tight drop-shadow-lg">
                  {active.title}
                </h1>
                <p className="mt-1.5 line-clamp-2 text-[12px] leading-relaxed text-white/60">{active.description}</p>
                <div className="mt-3 flex items-center gap-2">
                  <span className="btn-primary px-4 py-2.5 text-[13px]">
                    <PlayIcon className="h-4 w-4" /> {t("Watch now")}
                  </span>
                  <span className="btn-ghost px-4 py-2.5 text-[13px]">{t("Details")}</span>
                </div>
              </div>
            </div>
          </Link>
          <div className="mt-3 flex justify-center gap-1.5">
            {feed.featured.map((f, i) => (
              <button
                key={f.id}
                aria-label={`Slide ${i + 1}`}
                onClick={() => setHero(i)}
                className={`h-1.5 rounded-full transition-all ${i === hero ? "w-6 bg-bloom-500" : "w-1.5 bg-white/20"}`}
              />
            ))}
          </div>
        </section>
      )}

      {feed.continue_watching.length > 0 && (
        <section>
          <SectionHeader title={t("Continue watching")} action={t("History")} to="/profile" />
          <Rail items={feed.continue_watching} />
        </section>
      )}

      <section>
        <SectionHeader title={t("Trending now")} action={t("Catalog")} to="/catalog" />
        <Rail items={feed.trending} />
      </section>

      <section>
        <SectionHeader title={t("Fresh releases")} action={t("See all")} to="/catalog?sort=newest" />
        <Rail items={feed.new_releases} />
      </section>

      <section>
        <SectionHeader title={t("Browse by genre")} action={t("All genres")} to="/genres" />
        <div className="no-scrollbar -mx-5 flex gap-2 overflow-x-auto px-5">
          {feed.genres.map((g) => (
            <Link
              key={g.id}
              to={`/catalog?genre=${g.slug}`}
              className="flex shrink-0 items-center gap-2 rounded-2xl border border-white/[0.07] bg-white/[0.04] px-3.5 py-2.5 text-xs font-semibold text-white/80 transition active:scale-95"
            >
              <span className="text-sm">{g.emoji || "🎭"}</span>
              {g.name}
              <span className="rounded-full bg-white/[0.06] px-1.5 py-0.5 text-[10px] text-white/40">{g.count}</span>
            </Link>
          ))}
        </div>
      </section>

      <Link
        to="/friends"
        className="relative block overflow-hidden rounded-[26px] border border-bloom-500/25 bg-gradient-to-br from-bloom-500/20 via-iris-600/15 to-transparent p-5"
      >
        <div className="absolute -right-6 -top-8 h-32 w-32 rounded-full bg-bloom-500/20 blur-2xl" />
        <p className="text-[10px] font-bold uppercase tracking-[0.2em] text-bloom-300">{t("Invite friends")}</p>
        <h3 className="mt-1 font-display text-lg font-extrabold leading-tight">
          {t("Share anime. Earn points.")} <span className="gradient-text">{t("Climb the leaderboard.")}</span>
        </h3>
        <p className="mt-1 text-xs text-white/55">{t("Your personal invite link is ready.")}</p>
        <span className="mt-3 inline-flex rounded-xl bg-white px-3.5 py-2 text-xs font-bold text-ink-950">
          {t("Get my link →")}
        </span>
      </Link>

      <p className="pb-1 text-center text-[10px] text-white/25">
        {t("Media links point to legally licensed sources.")}
      </p>
    </div>
  );
}
