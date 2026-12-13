import { useEffect } from "react";
import { Navigate, Route, Routes, useNavigate } from "react-router-dom";
import { Layout } from "./components/Layout";
import { useAuth } from "./lib/auth";
import { useI18n } from "./lib/i18n";
import { HomePage } from "./pages/Home";
import { CatalogPage } from "./pages/Catalog";
import { SearchPage } from "./pages/Search";
import { AnimeDetailPage } from "./pages/AnimeDetail";
import { GenresPage } from "./pages/Genres";
import { FavoritesPage } from "./pages/Favorites";
import { ProfilePage } from "./pages/Profile";
import { FriendsPage } from "./pages/Friends";
import { NotificationsPage } from "./pages/Notifications";

function BootScreen() {
  return (
    <div className="grid min-h-screen place-items-center px-8">
      <div className="flex flex-col items-center gap-5 animate-fade-in">
        <div className="relative grid h-20 w-20 place-items-center rounded-3xl bg-gradient-to-br from-bloom-500 to-iris-500 font-display text-3xl font-black shadow-glow animate-float">
          A
        </div>
        <div>
          <div className="text-center font-display text-xl font-extrabold tracking-tight">
            Ani<span className="gradient-text">Verse</span>
          </div>
          <div className="mt-3 h-1 w-32 overflow-hidden rounded-full bg-white/10">
            <div className="h-full w-1/2 animate-[shimmer_1.2s_infinite] rounded-full bg-gradient-to-r from-bloom-500 to-iris-400" />
          </div>
        </div>
      </div>
    </div>
  );
}

function Gate({ children }: { children: React.ReactNode }) {
  const { loading, profile, error, loginDev } = useAuth();
  const { t } = useI18n();
  if (loading) return <BootScreen />;
  if (!profile) {
    return (
      <div className="mx-auto flex min-h-screen w-full max-w-[560px] flex-col items-center justify-center gap-5 px-8 text-center">
        <div className="grid h-16 w-16 place-items-center rounded-3xl bg-gradient-to-br from-bloom-500 to-iris-500 font-display text-2xl font-black shadow-glow">
          A
        </div>
        <h1 className="font-display text-2xl font-extrabold">AniVerse</h1>
        <p className="max-w-[300px] text-sm text-white/55">
          {error || t("Open this app inside Telegram to sign in.")}
        </p>
        <button className="btn-primary" onClick={loginDev}>
          {t("Continue as guest")}
        </button>
      </div>
    );
  }
  return <>{children}</>;
}

export default function App() {
  const navigate = useNavigate();
  useEffect(() => {
    const anime = new URLSearchParams(window.location.search).get("anime");
    if (anime) navigate(`/anime/${anime}`, { replace: true });
  }, [navigate]);

  return (
    <Gate>
      <Routes>
        <Route element={<Layout />}>
          <Route index element={<HomePage />} />
          <Route path="catalog" element={<CatalogPage />} />
          <Route path="catalog/:genre" element={<CatalogPage />} />
          <Route path="search" element={<SearchPage />} />
          <Route path="genres" element={<GenresPage />} />
          <Route path="anime/:slug" element={<AnimeDetailPage />} />
          <Route path="favorites" element={<FavoritesPage />} />
          <Route path="profile" element={<ProfilePage />} />
          <Route path="friends" element={<FriendsPage />} />
          <Route path="notifications" element={<NotificationsPage />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Route>
      </Routes>
    </Gate>
  );
}
