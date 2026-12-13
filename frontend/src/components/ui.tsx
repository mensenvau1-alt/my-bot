import type { ReactNode } from "react";
import { Link } from "react-router-dom";
import { useI18n } from "../lib/i18n";

export function SectionHeader({ title, action, to }: { title: string; action?: string; to?: string }) {
  return (
    <div className="mb-3 flex items-end justify-between">
      <h2 className="font-display text-[17px] font-bold tracking-tight text-white">{title}</h2>
      {action && to && (
        <Link to={to} className="text-xs font-semibold text-bloom-300/90 transition hover:text-bloom-300">
          {action} ↗
        </Link>
      )}
    </div>
  );
}

export function CardSkeleton({ count = 4 }: { count?: number }) {
  return (
    <div className="flex gap-3 overflow-hidden">
      {Array.from({ length: count }).map((_, i) => (
        <div key={i} className="w-[132px] shrink-0">
          <div className="skeleton aspect-[3/4] w-full" />
          <div className="skeleton mt-2 h-3 w-4/5" />
          <div className="skeleton mt-1.5 h-2.5 w-3/5" />
        </div>
      ))}
    </div>
  );
}

export function EmptyState({ icon, title, text, action }: { icon: string; title: string; text?: string; action?: ReactNode }) {
  return (
    <div className="card flex flex-col items-center gap-3 px-6 py-12 text-center animate-fade-up">
      <div className="grid h-16 w-16 place-items-center rounded-3xl bg-gradient-to-br from-bloom-500/20 to-iris-500/20 text-3xl">
        {icon}
      </div>
      <h3 className="font-display text-base font-bold">{title}</h3>
      {text && <p className="max-w-[280px] text-sm leading-relaxed text-white/50">{text}</p>}
      {action}
    </div>
  );
}

export function Loader({ label }: { label?: string }) {
  const { t } = useI18n();
  const text = label ?? t("Loading");
  return (
    <div className="flex flex-col items-center justify-center gap-3 py-14 text-white/50 animate-fade-in">
      <div className="relative h-10 w-10">
        <div className="absolute inset-0 rounded-full border-2 border-white/10" />
        <div className="absolute inset-0 animate-spin rounded-full border-2 border-transparent border-t-bloom-500" />
      </div>
      <p className="text-xs font-medium tracking-wide">{text}…</p>
    </div>
  );
}

export function ErrorState({ message, onRetry }: { message: string; onRetry?: () => void }) {
  const { t } = useI18n();
  return (
    <EmptyState
      icon="⚠️"
      title={t("Something went wrong")}
      text={message}
      action={
        onRetry ? (
          <button onClick={onRetry} className="btn-ghost mt-1">
            {t("Try again")}
          </button>
        ) : undefined
      }
    />
  );
}

export function StatusDot({ status }: { status: string }) {
  const { lang } = useI18n();
  const map: Record<string, string> = {
    ongoing: "bg-emerald-400",
    completed: "bg-sky-400",
    upcoming: "bg-amber-400",
  };
  const labels: Record<string, Record<string, string>> = {
    uz: { ongoing: "Davom etmoqda", completed: "Yakunlangan", upcoming: "Tez kunda" },
    ru: { ongoing: "Выходит", completed: "Завершён", upcoming: "Скоро" },
    en: { ongoing: "Ongoing", completed: "Completed", upcoming: "Upcoming" },
  };
  return (
    <span className="inline-flex items-center gap-1.5">
      <span className={`h-1.5 w-1.5 rounded-full ${map[status] || "bg-white/40"}`} />
      {labels[lang]?.[status] ?? status}
    </span>
  );
}

export function Badge({ children }: { children: React.ReactNode }) {
  return <span className="mt-1.5 inline-flex rounded-full bg-white/[0.06] px-2 py-0.5 text-[10px] font-medium text-white/50">{children}</span>;
}

export function StatTile({ label, value, icon }: { label: string; value: string | number; icon: string }) {  return (
    <div className="card px-3 py-3">
      <div className="text-base">{icon}</div>
      <div className="mt-1 font-display text-xl font-extrabold leading-none">{value}</div>
      <div className="mt-1 text-[10px] font-medium uppercase tracking-wide text-white/40">{label}</div>
    </div>
  );
}
