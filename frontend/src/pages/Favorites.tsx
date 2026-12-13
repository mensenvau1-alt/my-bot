import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { endpoints, type AnimeCard } from "../lib/api";
import { EmptyState, ErrorState } from "../components/ui";
import { PosterCard } from "../components/PosterCard";
import { useI18n } from "../lib/i18n";

export function FavoritesPage() {
  const { t } = useI18n();
  const [items, setItems] = useState<AnimeCard[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = () => {
    setError(null);
    endpoints
      .favorites()
      .then((data) => setItems(data.items))
      .catch((err) => setError(err.message));
  };

  useEffect(load, []);

  return (
    <div className="space-y-5">
      <div>
        <h1 className="font-display text-[26px] font-extrabold tracking-tight">{t("Favorites")}</h1>
        <p className="mt-0.5 text-xs text-white/45">
          {items ? t("{count} saved titles", { count: items.length }) : t("Loading your list…")}
        </p>
      </div>

      {error ? (
        <ErrorState message={error} onRetry={load} />
      ) : !items ? (
        <div className="grid grid-cols-2 gap-x-3 gap-y-5">
          {Array.from({ length: 4 }).map((_, i) => (
            <div key={i}>
              <div className="skeleton aspect-[3/4] w-full rounded-2xl" />
              <div className="skeleton mt-2 h-3 w-4/5" />
            </div>
          ))}
        </div>
      ) : items.length === 0 ? (
        <EmptyState
          icon="💔"
          title={t("No favorites yet")}
          text={t("Tap the heart on any anime to save it here.")}
          action={
            <Link to="/catalog" className="btn-primary mt-1">
              {t("Browse catalog")}
            </Link>
          }
        />
      ) : (
        <div className="grid grid-cols-2 gap-x-3 gap-y-5">
          {items.map((anime, i) => (
            <PosterCard key={anime.id} anime={anime} index={i} wide />
          ))}
        </div>
      )}
    </div>
  );
}
