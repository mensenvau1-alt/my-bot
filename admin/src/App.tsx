import { Navigate, Route, Routes } from "react-router-dom";
import { Layout } from "./components/Layout";
import { useAdminAuth } from "./lib/auth";
import { LoginPage } from "./pages/Login";
import { DashboardPage } from "./pages/Dashboard";
import { AnimeListPage } from "./pages/AnimeList";
import { AnimeEditorPage } from "./pages/AnimeEditor";
import { GenresPage } from "./pages/Genres";
import { ChannelsPage } from "./pages/Channels";
import { UsersPage } from "./pages/Users";
import { BroadcastPage } from "./pages/Broadcast";
import { SettingsPage } from "./pages/Settings";
import { LogsPage } from "./pages/Logs";

function Protected({ children }: { children: React.ReactNode }) {
  const { admin, loading } = useAdminAuth();
  if (loading)
    return (
      <div className="grid min-h-screen place-items-center">
        <div className="h-10 w-10 animate-spin rounded-full border-2 border-white/10 border-t-accent-400" />
      </div>
    );
  if (!admin) return <Navigate to="/login" replace />;
  return <>{children}</>;
}

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route
        element={
          <Protected>
            <Layout />
          </Protected>
        }
      >
        <Route index element={<DashboardPage />} />
        <Route path="anime" element={<AnimeListPage />} />
        <Route path="anime/new" element={<AnimeEditorPage />} />
        <Route path="anime/:id" element={<AnimeEditorPage />} />
        <Route path="genres" element={<GenresPage />} />
        <Route path="channels" element={<ChannelsPage />} />
        <Route path="users" element={<UsersPage />} />
        <Route path="broadcast" element={<BroadcastPage />} />
        <Route path="settings" element={<SettingsPage />} />
        <Route path="logs" element={<LogsPage />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
    </Routes>
  );
}
