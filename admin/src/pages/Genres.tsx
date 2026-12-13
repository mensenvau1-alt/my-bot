import { useEffect, useState } from "react";
import { adminApi, type Genre } from "../lib/api";
import { EmptyRow, Modal, PageHeader, Toast } from "../components/ui";
import { useI18n } from "../lib/i18n";

const blank = { name: "", slug: "", emoji: "" };

export function GenresPage() {
  const { t } = useI18n();
  const [genres, setGenres] = useState<Genre[] | null>(null);
  const [modal, setModal] = useState(false);
  const [editing, setEditing] = useState<Genre | null>(null);
  const [form, setForm] = useState(blank);
  const [toast, setToast] = useState<string | null>(null);

  const load = () => adminApi.genres().then(setGenres).catch(() => setGenres([]));
  useEffect(() => {
    load();
  }, []);

  const notify = (msg: string) => {
    setToast(msg);
    window.setTimeout(() => setToast(null), 2500);
  };

  const open = (genre?: Genre) => {
    setEditing(genre || null);
    setForm(genre ? { name: genre.name, slug: genre.slug, emoji: genre.emoji || "" } : blank);
    setModal(true);
  };

  const save = async () => {
    if (!form.name.trim()) return;
    try {
      if (editing) await adminApi.updateGenre(editing.id, form);
      else await adminApi.createGenre(form);
      setModal(false);
      load();
      notify(editing ? t("Genre updated") : t("Genre created"));
    } catch (err) {
      notify(err instanceof Error ? err.message : t("Save failed"));
    }
  };

  const remove = async (genre: Genre) => {
    if (!window.confirm(t("Delete genre \"{name}\"?", { name: genre.name }))) return;
    try {
      await adminApi.deleteGenre(genre.id);
      load();
    } catch (err) {
      notify(err instanceof Error ? err.message : t("Delete failed"));
    }
  };

  return (
    <div>
      {toast && <Toast message={toast} />}
      <PageHeader
        title={t("Genres")}
        subtitle={t("Categories used for filtering and browsing")}
        actions={
          <button className="btn-primary" onClick={() => open()}>
            {t("+ Add genre")}
          </button>
        }
      />
      <div className="card overflow-hidden">
        <table className="w-full">
          <thead className="border-b border-white/[0.06] bg-white/[0.02]">
            <tr>
              <th className="th">{t("Name")}</th>
              <th className="th">{t("Slug")}</th>
              <th className="th text-right">{t("Actions")}</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-white/[0.04]">
            {!genres ? (
              <EmptyRow colSpan={3} text={t("Loading…")} />
            ) : genres.length === 0 ? (
              <EmptyRow colSpan={3} text={t("No genres yet. Add the first one.")} />
            ) : (
              genres.map((genre) => (
                <tr key={genre.id} className="hover:bg-white/[0.02]">
                  <td className="td font-medium text-slate-200">
                    {genre.emoji} {genre.name}
                  </td>
                  <td className="td text-slate-500">{genre.slug}</td>
                  <td className="td">
                    <div className="flex justify-end gap-2">
                      <button className="rounded-lg border border-white/10 px-2.5 py-1 text-[11px] font-semibold text-slate-300 hover:bg-white/5" onClick={() => open(genre)}>
                        {t("Edit")}
                      </button>
                      <button className="rounded-lg border border-rose-500/30 px-2.5 py-1 text-[11px] font-semibold text-rose-300 hover:bg-rose-500/10" onClick={() => remove(genre)}>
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

      <Modal title={editing ? t("Edit genre") : t("Add genre")} open={modal} onClose={() => setModal(false)}>
        <div className="space-y-3">
          <div>
            <label className="label">{t("Name *")}</label>
            <input className="input" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} />
          </div>
          <div>
            <label className="label">{t("Slug (optional)")}</label>
            <input className="input" placeholder={t("auto-generated")} value={form.slug} onChange={(e) => setForm({ ...form, slug: e.target.value })} />
          </div>
          <div>
            <label className="label">{t("Emoji")}</label>
            <input className="input" placeholder="⚔️" value={form.emoji} onChange={(e) => setForm({ ...form, emoji: e.target.value })} />
          </div>
          <div className="flex justify-end gap-2 pt-1">
            <button className="btn-ghost" onClick={() => setModal(false)}>
              {t("Cancel")}
            </button>
            <button className="btn-primary" onClick={save}>
              {t("Save")}
            </button>
          </div>
        </div>
      </Modal>
    </div>
  );
}
