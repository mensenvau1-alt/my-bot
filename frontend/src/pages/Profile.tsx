import { Link } from "react-router-dom";
import { useAuth } from "../lib/auth";
import { shareLink } from "../lib/telegram";
import { LanguagePicker, useI18n } from "../lib/i18n";
import { BellIcon, GiftIcon, HeartIcon, ShareIcon, StarIcon } from "../components/Icons";
import { StatTile } from "../components/ui";

export function ProfilePage() {
  const { profile } = useAuth();
  const { t, lang } = useI18n();
  if (!profile) return null;
  const { user, stats } = profile;
  const initial = (user.first_name || "A").charAt(0).toUpperCase();

  return (
    <div className="space-y-5">
      <div className="relative overflow-hidden rounded-[28px] border border-white/[0.07] bg-gradient-to-br from-bloom-500/20 via-ink-800 to-iris-600/20 p-5">
        <div className="absolute -right-10 -top-12 h-40 w-40 rounded-full bg-bloom-500/20 blur-3xl" />
        <div className="relative flex items-center gap-4">
          {user.photo_url ? (
            <img src={user.photo_url} alt="" className="h-16 w-16 rounded-2xl border border-white/15 object-cover" />
          ) : (
            <div className="grid h-16 w-16 place-items-center rounded-2xl bg-gradient-to-br from-bloom-500 to-iris-500 font-display text-2xl font-black">
              {initial}
            </div>
          )}
          <div className="min-w-0">
            <h1 className="truncate font-display text-xl font-extrabold leading-tight">
              {user.first_name} {user.last_name || ""}
            </h1>
            <p className="mt-0.5 truncate text-xs text-white/50">
              {user.username ? `@${user.username}` : `ID ${user.telegram_id}`}
            </p>
            <div className="mt-2 inline-flex items-center gap-1 rounded-full bg-white/10 px-2.5 py-1 text-[10px] font-bold">
              <StarIcon className="h-3 w-3 text-amber-300" />
              {t("Rank #{rank} • {points} points", { rank: stats.rank, points: stats.points })}
            </div>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-3 gap-2">
        <StatTile icon="♥" label={t("Favorites")} value={stats.favorites} />
        <StatTile icon="👁" label={t("Viewed")} value={stats.recently_viewed} />
        <StatTile icon="👥" label={t("Invited")} value={stats.referrals} />
      </div>

      <div className="card p-1.5">
        <Link to="/favorites" className="flex items-center gap-3 rounded-2xl px-3 py-3.5 active:bg-white/[0.04]">
          <HeartIcon className="h-5 w-5 text-bloom-400" />
          <span className="flex-1 text-sm font-medium">{t("My favorites")}</span>
          <span className="text-xs text-white/30">{stats.favorites}</span>
          <span className="text-white/25">›</span>
        </Link>
        <Link to="/friends" className="flex items-center gap-3 rounded-2xl px-3 py-3.5 active:bg-white/[0.04]">
          <GiftIcon className="h-5 w-5 text-iris-400" />
          <span className="flex-1 text-sm font-medium">{t("Friends & referrals")}</span>
          <span className="text-white/25">›</span>
        </Link>
        <Link to="/notifications" className="flex items-center gap-3 rounded-2xl px-3 py-3.5 active:bg-white/[0.04]">
          <BellIcon className="h-5 w-5 text-amber-300" />
          <span className="flex-1 text-sm font-medium">{t("Notifications")}</span>
          <span className="text-white/25">›</span>
        </Link>
      </div>

      {/* Interface language: independent from the anime dubbing language. */}
      <div className="card space-y-2.5 p-4">
        <div>
          <p className="text-[10px] font-bold uppercase tracking-[0.18em] text-white/35">{t("Interface language")}</p>
          <p className="mt-1 text-[11px] text-white/40">{t("Choose the language of the app")}</p>
        </div>
        <LanguagePicker />
      </div>

      <div className="card space-y-3 p-4">
        <div>
          <p className="text-[10px] font-bold uppercase tracking-[0.18em] text-white/35">{t("Your invite link")}</p>
          <p className="mt-1.5 truncate rounded-xl bg-white/[0.05] px-3 py-2.5 font-mono text-[11px] text-white/70">
            {profile.referral_link}
          </p>
        </div>
        <div className="flex gap-2">
          <button
            className="btn-primary flex-1 py-2.5 text-xs"
            onClick={() => shareLink(profile.referral_link, t("Join AniVerse with me"))}
          >
            <ShareIcon className="h-4 w-4" /> {t("Share invite")}
          </button>
          <Link to="/friends" className="btn-ghost flex-1 py-2.5 text-xs">
            {t("Leaderboard")}
          </Link>
        </div>
      </div>

      <div className="card px-4 py-3.5 text-xs text-white/45">
        <div className="flex items-center justify-between border-b border-white/[0.06] pb-2.5">
          <span>{t("Member since")}</span>
          <span className="font-medium text-white/75">
            {new Date(user.created_at).toLocaleDateString(lang === "en" ? "en-GB" : lang === "ru" ? "ru-RU" : "uz-UZ", {
              month: "short",
              year: "numeric",
            })}
          </span>
        </div>
        <div className="flex items-center justify-between pt-2.5">
          <span>{t("Bot")}</span>
          <span className="font-medium text-white/75">@{profile.bot_username}</span>
        </div>
      </div>
    </div>
  );
}
