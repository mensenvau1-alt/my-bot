import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { endpoints, type GenreWithCount } from "../lib/api";
import { Badge } from "../components/ui";
import { useI18n } from "../lib/i18n";

export function GenresPage() {
  const { t } = useI18n();
  const [genres, setGenres] = useState<GenreWithCount[] | null>(null);

  useEffect(() => {
    endpoints.filters().then((f) => setGenres(f.genres)).catch(() => setGenres([]));
  }, []);

  return (
    <div className="space-y-5">
      <div>
        <h1 className="font-display text-[26px] font-extrabold tracking-tight">{t("Genres")}</h1>
        <p className="mt-0.5 text-xs text-white/45">{t("Explore the catalog by mood and theme.")}</p>
      </div>
      {!genres ? (
        <div className="grid grid-cols-2 gap-2.5">
          {Array.from({ length: 8 }).map((_, i) => (
            <div key={i} className="skeleton h-[74px] rounded-2xl" />
          ))}
        </div>
      ) : (
        <div className="grid grid-cols-2 gap-2.5">
          {genres.map((g, i) => (
            <Link
              key={g.id}
              to={`/catalog?genre=${g.slug}`}
              className="group relative overflow-hidden rounded-2xl border border-white/[0.06] bg-gradient-to-br from-ink-700 to-ink-800 p-3.5 animate-fade-up active:scale-[0.98]"
              style={{ animationDelay: `${Math.min(i, 10) * 35}ms` }}
            >
              <div className="absolute -right-3 -top-4 text-5xl opacity-15 transition group-hover:opacity-25">
                {g.emoji || "🎭"}
              </div>
              <p className="text-sm font-bold">{g.name}</p>
              <Badge>{t("{count} titles", { count: g.count })}</Badge>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}
