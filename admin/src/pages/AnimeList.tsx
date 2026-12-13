import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { adminApi, type AnimeCard } from "../lib/api";
import { EmptyRow, PageHeader, StatusBadge } from "../components/ui";
import { useI18n } from "../lib/i18n";

export function AnimeListPage() {
  const { t } = useI18n();
  const [items, setItems] = useState<AnimeCard[] | null>(null);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [query, setQuery] = useState("");
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async (q: string, p: number) => {
    setError(null);
    try {
      const data = await adminApi.animeList(q, p);
      setItems(data.items);
      setTotal(data.total);
      setPage(data.page);
    } catch (err) {
      setError(err instanceof Error ? err.message : t("Could not load anime"));
      setItems([]);
    }
  }, [t]);

  useEffect(() => {
    const timer = window.setTimeout(() => load(query, 1), 250);
    return () => window.clearTimeout(timer);
  }, [query, load]);

  const remove = async (anime: AnimeCard) => {
    if (!window.confirm(t("Delete \"{title}\"? Episodes and favorites are removed too.", { title: anime.title }))) return;
    try {
      await adminApi.deleteAnime(anime.id);
      load(query, page);
    } catch (err) {
      window.alert(err instanceof Error ? err.message : t("Delete failed"));
    }
  };

  return (
    <div>
      <PageHeader
        title={t("Anime")}
        subtitle={t("{count} titles in the catalog", { count: total })}
        actions={
          <Link to="/anime/new" className="btn-primary">
            {t("+ Add anime")}
          </Link>
        }
      />

      <div className="mb-4 max-w-sm">
        <input
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder={t("Search by title…")}
          className="input"
        />
      </div>

      {error && <div className="mb-4 rounded-xl border border-rose-500/30 bg-rose-500/10 px-3 py-2 text-xs text-rose-300">{error}</div>}

      <div className="card overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full min-w-[720px]">
            <thead className="border-b border-white/[0.06] bg-white/[0.02]">
              <tr>
                <th className="th">{t("Title")}</th>
                <th className="th">{t("Year")}</th>
                <th className="th">{t("Rating")}</th>
                <th className="th">{t("Episodes")}</th>
                <th className="th">{t("Status")}</th>
                <th className="th text-right">{t("Actions")}</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-white/[0.04]">
              {!items ? (
                Array.from({ length: 5 }).map((_, i) => (
                  <tr key={i}>
                    <td colSpan={6} className="px-4 py-3">
                      <div className="h-9 animate-pulse rounded-lg bg-white/[0.04]" />
                    </td>
                  </tr>
                ))
              ) : items.length === 0 ? (
                <EmptyRow colSpan={6} text={t("No anime found.")} />
              ) : (
                items.map((anime) => (
                  <tr key={anime.id} className="hover:bg-white/[0.02]">
                    <td className="td">
                      <div className="flex items-center gap-3">
                        {anime.poster_url ? (
                          <img src={anime.poster_url} alt="" className="h-12 w-9 rounded-lg object-cover" />
                        ) : (
                          <div className="grid h-12 w-9 place-items-center rounded-lg bg-white/[0.06]">🎬</div>
                        )}
                        <div className="min-w-0">
                          <Link to={`/anime/${anime.id}`} className="block truncate text-sm font-semibold text-slate-100 hover:text-accent-300">
                            {anime.title}
                          </Link>
                          <p className="truncate text-[10px] text-slate-500">
                            {anime.genres.map((g) => g.name).join(", ") || t("No genres")}
                          </p>
                        </div>
                      </div>
                    </td>
                    <td className="td">{anime.year}</td>
                    <td className="td">★ {anime.rating.toFixed(1)}</td>
                    <td className="td">{anime.episodes_total}</td>
                    <td className="td">
                      <StatusBadge status={anime.status} />
                    </td>
                    <td className="td">
                      <div className="flex items-center justify-end gap-2">
                        <Link to={`/anime/${anime.id}`} className="rounded-lg border border-white/10 px-2.5 py-1 text-[11px] font-semibold text-slate-300 hover:bg-white/5">
                          {t("Edit")}
                        </Link>
                        <button onClick={() => remove(anime)} className="rounded-lg border border-rose-500/30 px-2.5 py-1 text-[11px] font-semibold text-rose-300 hover:bg-rose-500/10">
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

      {total > 20 && (
        <div className="mt-4 flex items-center justify-between text-xs text-slate-500">
          <span>
            {t("Page")} {page} / {Math.ceil(total / 20)}
          </span>
          <div className="flex gap-2">
            <button className="btn-ghost !py-1.5 !text-xs" disabled={page <= 1} onClick={() => load(query, page - 1)}>
              {t("Previous")}
            </button>
            <button className="btn-ghost !py-1.5 !text-xs" disabled={page >= Math.ceil(total / 20)} onClick={() => load(query, page + 1)}>
              {t("Next")}
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
