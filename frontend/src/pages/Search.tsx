import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { endpoints, type AnimeCard, type GenreWithCount } from "../lib/api";
import { EmptyState, Loader } from "../components/ui";
import { PosterWide } from "../components/PosterCard";
import { SearchIcon } from "../components/Icons";
import { useI18n } from "../lib/i18n";

type Suggestion = { id: number; slug: string; title: string; poster_url: string | null; year: number };

export function SearchPage() {
  const { t } = useI18n();
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<AnimeCard[]>([]);
  const [suggestions, setSuggestions] = useState<Suggestion[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [genres, setGenres] = useState<GenreWithCount[]>([]);
  const [page, setPage] = useState(1);
  const [pages, setPages] = useState(0);
  const [total, setTotal] = useState(0);
  const debounce = useRef<number>();
  const inputRef = useRef<HTMLInputElement>(null);
  const trimmed = query.trim();

  useEffect(() => {
    endpoints.filters().then((f) => setGenres(f.genres.slice(0, 8))).catch(() => undefined);
  }, []);

  useEffect(() => {
    window.clearTimeout(debounce.current);
    if (trimmed.length < 2) {
      setSuggestions([]);
      setResults([]);
      setTotal(0);
      return;
    }
    debounce.current = window.setTimeout(async () => {
      try {
        setSuggestions(await endpoints.suggest(trimmed));
      } catch {
        setSuggestions([]);
      }
    }, 280);
    return () => window.clearTimeout(debounce.current);
  }, [trimmed]);

  useEffect(() => {
    if (trimmed.length < 2) return;
    let alive = true;
    setLoading(true);
    setError(null);
    endpoints
      .catalog({ q: trimmed, page: 1, limit: 20 })
      .then((data) => {
        if (!alive) return;
        setResults(data.items);
        setTotal(data.total);
        setPage(data.page);
        setPages(data.pages);
      })
      .catch((err) => alive && setError(err.message))
      .finally(() => alive && setLoading(false));
    return () => {
      alive = false;
    };
  }, [trimmed]);

  const loadMore = async () => {
    const data = await endpoints.catalog({ q: trimmed, page: page + 1, limit: 20 });
    setResults((prev) => [...prev, ...data.items]);
    setPage(data.page);
    setPages(data.pages);
  };

  return (
    <div className="space-y-5">
      <div>
        <h1 className="font-display text-[26px] font-extrabold tracking-tight">{t("Search")}</h1>
        <p className="mt-0.5 text-xs text-white/45">{t("Find any title in the catalog.")}</p>
      </div>

      <div className="relative">
        <SearchIcon className="pointer-events-none absolute left-4 top-1/2 h-5 w-5 -translate-y-1/2 text-white/35" />
        <input
          ref={inputRef}
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder={t("Anime name or keyword…")}
          autoFocus
          className="w-full rounded-2xl border border-white/10 bg-ink-800/80 py-3.5 pl-12 pr-4 text-sm text-white placeholder:text-white/30 outline-none transition focus:border-bloom-500/60 focus:ring-2 focus:ring-bloom-500/20"
        />
        {query && (
          <button
            onClick={() => {
              setQuery("");
              inputRef.current?.focus();
            }}
            className="absolute right-3 top-1/2 -translate-y-1/2 rounded-full bg-white/10 px-2 py-0.5 text-xs text-white/60"
          >
            ✕
          </button>
        )}
      </div>

      {trimmed.length >= 2 && suggestions.length > 0 && results.length === 0 && (
        <div className="card divide-y divide-white/[0.05] overflow-hidden">
          {suggestions.map((s) => (
            <Link key={s.id} to={`/anime/${s.slug}`} className="flex items-center gap-3 px-3 py-2.5 active:bg-white/[0.04]">
              {s.poster_url ? (
                <img src={s.poster_url} alt={s.title} className="h-12 w-9 rounded-lg object-cover" />
              ) : (
                <div className="grid h-12 w-9 place-items-center rounded-lg bg-white/10">🎬</div>
              )}
              <div className="min-w-0">
                <p className="truncate text-sm font-medium">{s.title}</p>
                <p className="text-xs text-white/40">{s.year}</p>
              </div>
            </Link>
          ))}
        </div>
      )}

      {trimmed.length < 2 ? (
        <div className="space-y-5">
          <div>
            <h2 className="mb-2 font-display text-sm font-bold text-white/80">{t("Popular genres")}</h2>
            <div className="grid grid-cols-2 gap-2">
              {genres.map((g) => (
                <Link
                  key={g.id}
                  to={`/catalog?genre=${g.slug}`}
                  className="flex items-center justify-between rounded-2xl border border-white/[0.06] bg-white/[0.04] px-3.5 py-3 text-xs font-semibold text-white/80 active:scale-[0.98]"
                >
                  <span className="flex items-center gap-2">
                    <span>{g.emoji || "🎭"}</span>
                    {g.name}
                  </span>
                  <span className="text-white/30">{g.count}</span>
                </Link>
              ))}
            </div>
          </div>
          <EmptyState
            icon="✨"
            title={t("Start typing to search")}
            text={t("Search by title, alternative name or keyword.")}
          />
        </div>
      ) : loading ? (
        <Loader label={t("Searching")} />
      ) : error ? (
        <EmptyState icon="⚠️" title={t("Search failed")} text={error} />
      ) : results.length === 0 ? (
        <EmptyState
          icon="🫥"
          title={t("No results for “{query}”", { query: trimmed })}
          text={t("Check the spelling or try a shorter keyword.")}
        />
      ) : (
        <div className="space-y-2">
          <p className="text-xs text-white/40">{t("{count} results", { count: total })}</p>
          <div className="card divide-y divide-white/[0.04] p-1.5">
            {results.map((anime) => (
              <PosterWide key={anime.id} anime={anime} />
            ))}
          </div>
          {page < pages && (
            <button className="btn-ghost w-full" onClick={loadMore}>
              {t("Load more")}
            </button>
          )}
        </div>
      )}
    </div>
  );
}
