import { useCallback, useEffect, useRef, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { endpoints, type AnimeCard, type FilterOptions } from "../lib/api";
import { EmptyState, ErrorState } from "../components/ui";
import { PosterCard } from "../components/PosterCard";
import { useI18n } from "../lib/i18n";

const SORTS = [
  { value: "popular", key: "Popular" },
  { value: "rating", key: "Top rated" },
  { value: "newest", key: "Newest" },
  { value: "title", key: "A–Z" },
];

const DUBBING_LABELS: Record<string, string> = {
  uz: "🇺🇿 O‘zbekcha",
  ru: "🇷🇺 Русский",
  ja: "🇯🇵 日本語",
  en: "🇬🇧 English",
};

export function CatalogPage() {
  const { t } = useI18n();
  const [params, setParams] = useSearchParams();
  const [filters, setFilters] = useState<FilterOptions | null>(null);
  const [items, setItems] = useState<AnimeCard[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [pages, setPages] = useState(0);
  const [loading, setLoading] = useState(true);
  const [loadingMore, setLoadingMore] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const requestId = useRef(0);

  const genre = params.get("genre") || "";
  const year = params.get("year") || "";
  const status = params.get("status") || "";
  const dubbing = params.get("dubbing") || "";
  const sort = params.get("sort") || "popular";

  useEffect(() => {
    endpoints.filters().then(setFilters).catch(() => undefined);
  }, []);

  const setParam = (key: string, value: string) => {
    const next = new URLSearchParams(params);
    if (value) next.set(key, value);
    else next.delete(key);
    setParams(next, { replace: true });
  };

  const fetchPage = useCallback(
    async (nextPage: number, append: boolean) => {
      const id = ++requestId.current;
      append ? setLoadingMore(true) : setLoading(true);
      setError(null);
      try {
        const data = await endpoints.catalog({ page: nextPage, limit: 12, genre, year, status, dubbing, sort });
        if (id !== requestId.current) return;
        setItems((prev) => (append ? [...prev, ...data.items] : data.items));
        setTotal(data.total);
        setPage(data.page);
        setPages(data.pages);
      } catch (err) {
        if (id === requestId.current) setError(err instanceof Error ? err.message : t("Could not load catalog"));
      } finally {
        if (id === requestId.current) {
          setLoading(false);
          setLoadingMore(false);
        }
      }
    },
    [genre, year, status, dubbing, sort, t],
  );

  useEffect(() => {
    fetchPage(1, false);
  }, [fetchPage]);

  const activeGenre = filters?.genres.find((g) => g.slug === genre);

  return (
    <div className="space-y-4">
      <div>
        <h1 className="font-display text-[26px] font-extrabold tracking-tight">
          {activeGenre ? activeGenre.name : t("Catalog")}
        </h1>
        <p className="mt-0.5 text-xs text-white/45">
          {loading ? t("Loading titles…") : t("{total} titles available", { total })}
        </p>
      </div>

      <div className="no-scrollbar -mx-5 flex gap-2 overflow-x-auto px-5">
        <button className={`chip shrink-0 ${!status ? "chip-active" : ""}`} onClick={() => setParam("status", "")}>
          {t("All")}
        </button>
        {(filters?.statuses || ["ongoing", "completed", "upcoming"]).map((s) => (
          <button
            key={s}
            className={`chip shrink-0 ${status === s ? "chip-active" : ""}`}
            onClick={() => setParam("status", s)}
          >
            {s}
          </button>
        ))}
        <span className="mx-1 w-px shrink-0 bg-white/10" />
        {SORTS.map((s) => (
          <button
            key={s.value}
            className={`chip shrink-0 ${sort === s.value ? "chip-active" : ""}`}
            onClick={() => setParam("sort", s.value)}
          >
            {t(s.key)}
          </button>
        ))}
      </div>

      <div className="no-scrollbar -mx-5 flex gap-2 overflow-x-auto px-5">
        <select
          value={genre}
          onChange={(e) => setParam("genre", e.target.value)}
          className="shrink-0 rounded-full border border-white/10 bg-ink-800 px-3 py-1.5 text-xs font-medium text-white/80 outline-none"
        >
          <option value="">{t("All genres")}</option>
          {filters?.genres.map((g) => (
            <option key={g.id} value={g.slug}>
              {g.emoji ? `${g.emoji} ` : ""}
              {g.name}
            </option>
          ))}
        </select>
        <select
          value={year}
          onChange={(e) => setParam("year", e.target.value)}
          className="shrink-0 rounded-full border border-white/10 bg-ink-800 px-3 py-1.5 text-xs font-medium text-white/80 outline-none"
        >
          <option value="">{t("All years")}</option>
          {filters?.years.map((y) => (
            <option key={y} value={y}>
              {y}
            </option>
          ))}
        </select>
        {/* Dubbing (audio) language filter — separate from the interface language. */}
        <select
          value={dubbing}
          onChange={(e) => setParam("dubbing", e.target.value)}
          aria-label={t("Dubbing")}
          className="shrink-0 rounded-full border border-white/10 bg-ink-800 px-3 py-1.5 text-xs font-medium text-white/80 outline-none"
        >
          <option value="">{t("All dubbing")}</option>
          {(filters?.dubbing_languages || ["uz", "ru", "ja", "en"]).map((code) => (
            <option key={code} value={code}>
              {DUBBING_LABELS[code] || code}
            </option>
          ))}
        </select>
        {(genre || year || status || dubbing) && (
          <button
            className="chip shrink-0 text-bloom-300"
            onClick={() => setParams({ sort }, { replace: true })}
          >
            {t("Clear filters ✕")}
          </button>
        )}
      </div>

      {error ? (
        <ErrorState message={error} onRetry={() => fetchPage(1, false)} />
      ) : loading ? (
        <div className="grid grid-cols-2 gap-x-3 gap-y-5">
          {Array.from({ length: 6 }).map((_, i) => (
            <div key={i}>
              <div className="skeleton aspect-[3/4] w-full rounded-2xl" />
              <div className="skeleton mt-2 h-3 w-4/5" />
            </div>
          ))}
        </div>
      ) : items.length === 0 ? (
        <EmptyState
          icon="🔍"
          title={t("No title matches these filters")}
          text={t("Try another genre or year.")}
        />
      ) : (
        <>
          <div className="grid grid-cols-2 gap-x-3 gap-y-5">
            {items.map((anime, i) => (
              <PosterCard key={anime.id} anime={anime} index={i} wide />
            ))}
          </div>
          {page < pages && (
            <button className="btn-ghost w-full" onClick={() => fetchPage(page + 1, true)} disabled={loadingMore}>
              {loadingMore ? t("Loading…") : t("Load more ({left} left)", { left: total - items.length })}
            </button>
          )}
        </>
      )}
    </div>
  );
}
