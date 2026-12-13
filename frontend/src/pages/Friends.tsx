import { useEffect, useState } from "react";
import { endpoints } from "../lib/api";
import { useAuth } from "../lib/auth";
import { useI18n } from "../lib/i18n";
import { copyText, shareLink } from "../lib/telegram";
import { CheckIcon, CopyIcon, ShareIcon } from "../components/Icons";
import { EmptyState } from "../components/ui";

type Referral = { name: string; username: string | null; joined_at: string; points: number };
type Row = { rank: number; name: string; username: string | null; points: number; referrals: number; is_me: boolean };

export function FriendsPage() {
  const { profile } = useAuth();
  const { t } = useI18n();
  const [referrals, setReferrals] = useState<Referral[] | null>(null);
  const [rows, setRows] = useState<Row[] | null>(null);
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    endpoints.referrals().then(setReferrals).catch(() => setReferrals([]));
    endpoints.leaderboard().then(setRows).catch(() => setRows([]));
  }, []);

  if (!profile) return null;

  const copy = async () => {
    const ok = await copyText(profile.referral_link);
    setCopied(ok);
    window.setTimeout(() => setCopied(false), 1800);
  };

  return (
    <div className="space-y-5">
      <div>
        <h1 className="font-display text-[26px] font-extrabold tracking-tight">{t("Friends")}</h1>
        <p className="mt-0.5 text-xs text-white/45">{t("Invite friends and climb the leaderboard.")}</p>
      </div>

      <div className="relative overflow-hidden rounded-[26px] border border-bloom-500/25 bg-gradient-to-br from-bloom-500/20 via-iris-600/10 to-transparent p-5">
        <p className="text-[10px] font-bold uppercase tracking-[0.2em] text-bloom-300">{t("Your referral link")}</p>
        <p className="mt-2 break-all rounded-xl bg-ink-950/50 px-3 py-2.5 font-mono text-[11px] text-white/80">
          {profile.referral_link}
        </p>
        <div className="mt-3 flex gap-2">
          <button
            className="btn-primary flex-1 py-2.5 text-xs"
            onClick={() => shareLink(profile.referral_link, t("Join AniVerse with me"))}
          >
            <ShareIcon className="h-4 w-4" /> {t("Share")}
          </button>
          <button className="btn-ghost flex-1 py-2.5 text-xs" onClick={copy}>
            {copied ? <CheckIcon /> : <CopyIcon className="h-4 w-4" />}
            {copied ? t("Copied") : t("Copy link")}
          </button>
        </div>
        <div className="mt-4 grid grid-cols-3 gap-2 text-center">
          <div className="rounded-xl bg-ink-950/40 py-2">
            <div className="font-display text-lg font-extrabold">{profile.stats.referrals}</div>
            <div className="text-[10px] text-white/40">{t("Invited")}</div>
          </div>
          <div className="rounded-xl bg-ink-950/40 py-2">
            <div className="font-display text-lg font-extrabold">{profile.user.points}</div>
            <div className="text-[10px] text-white/40">{t("Points")}</div>
          </div>
          <div className="rounded-xl bg-ink-950/40 py-2">
            <div className="font-display text-lg font-extrabold">#{profile.stats.rank}</div>
            <div className="text-[10px] text-white/40">{t("Rank")}</div>
          </div>
        </div>
      </div>

      <section>
        <h2 className="mb-2 font-display text-[15px] font-bold">{t("Leaderboard")}</h2>
        {!rows ? (
          <div className="space-y-2">
            {Array.from({ length: 4 }).map((_, i) => (
              <div key={i} className="skeleton h-12 rounded-2xl" />
            ))}
          </div>
        ) : rows.length === 0 ? (
          <EmptyState icon="🏆" title={t("Leaderboard is empty")} text={t("Be the first to invite a friend.")} />
        ) : (
          <div className="card divide-y divide-white/[0.05] p-1.5">
            {rows.map((row) => (
              <div
                key={`${row.rank}-${row.name}`}
                className={`flex items-center gap-3 rounded-xl px-2.5 py-2.5 ${row.is_me ? "bg-bloom-500/10" : ""}`}
              >
                <span
                  className={`grid h-7 w-7 shrink-0 place-items-center rounded-full text-xs font-bold ${
                    row.rank === 1
                      ? "bg-amber-400/20 text-amber-300"
                      : row.rank === 2
                        ? "bg-slate-300/15 text-slate-200"
                        : row.rank === 3
                          ? "bg-orange-500/15 text-orange-300"
                          : "bg-white/[0.05] text-white/40"
                  }`}
                >
                  {row.rank}
                </span>
                <div className="min-w-0 flex-1">
                  <p className="truncate text-[13px] font-semibold">
                    {row.name} {row.is_me && <span className="text-[10px] text-bloom-300">{t("you")}</span>}
                  </p>
                  <p className="truncate text-[11px] text-white/35">
                    {row.username ? `@${row.username}` : t("member")} • {t("{count} invited", { count: row.referrals })}
                  </p>
                </div>
                <span className="shrink-0 text-xs font-bold text-white/70">{t("{count} pts", { count: row.points })}</span>
              </div>
            ))}
          </div>
        )}
      </section>

      <section>
        <h2 className="mb-2 font-display text-[15px] font-bold">{t("Your friends")}</h2>
        {!referrals ? (
          <div className="skeleton h-20 rounded-2xl" />
        ) : referrals.length === 0 ? (
          <EmptyState icon="👥" title={t("No friends yet")} text={t("Share your link to invite your first friend.")} />
        ) : (
          <div className="card divide-y divide-white/[0.05] p-1.5">
            {referrals.map((r, i) => (
              <div key={`${r.username}-${i}`} className="flex items-center justify-between px-3 py-3">
                <div className="min-w-0">
                  <p className="truncate text-[13px] font-medium">{r.name}</p>
                  <p className="text-[11px] text-white/35">
                    {r.username ? `@${r.username}` : t("member")} • {new Date(r.joined_at).toLocaleDateString()}
                  </p>
                </div>
                <span className="shrink-0 rounded-full bg-emerald-400/10 px-2 py-0.5 text-[10px] font-bold text-emerald-300">
                  +{r.points}
                </span>
              </div>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
