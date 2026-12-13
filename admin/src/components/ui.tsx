import { useEffect, type ReactNode } from "react";

export function PageHeader({ title, subtitle, actions }: { title: string; subtitle?: string; actions?: ReactNode }) {
  return (
    <div className="mb-5 flex flex-wrap items-end justify-between gap-3">
      <div>
        <h1 className="font-display text-2xl font-extrabold tracking-tight text-white">{title}</h1>
        {subtitle && <p className="mt-0.5 text-xs text-slate-500">{subtitle}</p>}
      </div>
      {actions && <div className="flex flex-wrap items-center gap-2">{actions}</div>}
    </div>
  );
}

export function StatCard({ label, value, hint, tone = "accent" }: { label: string; value: string | number; hint?: string; tone?: string }) {
  const tones: Record<string, string> = {
    accent: "from-accent-400/15 text-accent-300",
    brand: "from-brand-500/15 text-brand-400",
    emerald: "from-emerald-400/15 text-emerald-300",
    amber: "from-amber-400/15 text-amber-300",
    rose: "from-rose-400/15 text-rose-300",
  };
  return (
    <div className={`card bg-gradient-to-br ${tones[tone] || tones.accent} to-transparent p-4`}>
      <p className="text-[10px] font-bold uppercase tracking-wider text-slate-500">{label}</p>
      <p className="mt-1.5 font-display text-2xl font-extrabold text-white">{value}</p>
      {hint && <p className="mt-0.5 text-[11px] text-slate-500">{hint}</p>}
    </div>
  );
}

export function Modal({ title, open, onClose, children, wide }: { title: string; open: boolean; onClose: () => void; children: ReactNode; wide?: boolean }) {
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && onClose();
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose]);

  if (!open) return null;
  return (
    <div className="fixed inset-0 z-50 grid place-items-center bg-black/70 p-4 backdrop-blur-sm" onClick={onClose}>
      <div
        className={`max-h-[90vh] w-full overflow-y-auto rounded-2xl border border-white/10 bg-panel-900 p-5 shadow-2xl ${wide ? "max-w-3xl" : "max-w-lg"}`}
        onClick={(e) => e.stopPropagation()}
      >
        <div className="mb-4 flex items-center justify-between">
          <h3 className="font-display text-base font-bold text-white">{title}</h3>
          <button onClick={onClose} className="rounded-lg px-2 py-1 text-slate-400 hover:bg-white/5 hover:text-white">
            ✕
          </button>
        </div>
        {children}
      </div>
    </div>
  );
}

export function Toast({ message, tone = "ok" }: { message: string; tone?: "ok" | "error" }) {
  return (
    <div
      className={`fixed bottom-5 right-5 z-[60] rounded-xl border px-4 py-3 text-sm font-medium shadow-2xl ${
        tone === "ok" ? "border-emerald-400/30 bg-emerald-500/15 text-emerald-200" : "border-rose-400/30 bg-rose-500/15 text-rose-200"
      }`}
    >
      {message}
    </div>
  );
}

export function Toggle({ checked, onChange, label }: { checked: boolean; onChange: (value: boolean) => void; label: string }) {
  return (
    <label className="flex cursor-pointer items-center justify-between gap-3 rounded-xl border border-white/[0.06] bg-panel-950/40 px-3 py-2.5">
      <span className="text-xs font-medium text-slate-300">{label}</span>
      <button
        type="button"
        onClick={() => onChange(!checked)}
        className={`relative h-5 w-9 shrink-0 rounded-full transition ${checked ? "bg-accent-400" : "bg-white/15"}`}
        aria-pressed={checked}
      >
        <span
          className={`absolute top-0.5 h-4 w-4 rounded-full bg-white transition-all ${checked ? "left-[18px]" : "left-0.5"}`}
        />
      </button>
    </label>
  );
}

export function StatusBadge({ status }: { status: string }) {
  const map: Record<string, string> = {
    sent: "bg-emerald-400/10 text-emerald-300",
    scheduled: "bg-amber-400/10 text-amber-300",
    queued: "bg-sky-400/10 text-sky-300",
    sending: "bg-sky-400/10 text-sky-300",
    failed: "bg-rose-400/10 text-rose-300",
    pending: "bg-slate-400/10 text-slate-300",
    skipped: "bg-slate-400/10 text-slate-400",
    ongoing: "bg-emerald-400/10 text-emerald-300",
    completed: "bg-sky-400/10 text-sky-300",
    upcoming: "bg-amber-400/10 text-amber-300",
  };
  return <span className={`badge ${map[status] || "bg-white/10 text-slate-300"}`}>{status}</span>;
}

export function EmptyRow({ colSpan, text }: { colSpan: number; text: string }) {
  return (
    <tr>
      <td colSpan={colSpan} className="px-4 py-10 text-center text-sm text-slate-500">
        {text}
      </td>
    </tr>
  );
}
