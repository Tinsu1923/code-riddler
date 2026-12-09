import { Route, Routes } from "react-router-dom";
import Layout from "./components/Layout";
import ProtectedRoute from "./components/ProtectedRoute";
import { useAuth } from "./context/AuthContext";
import { DraftProvider } from "./context/DraftContext";
import BrowsePage from "./pages/BrowsePage";
import CreatePage from "./pages/CreatePage";
import HomePage from "./pages/HomePage";
import LeaderboardPage from "./pages/LeaderboardPage";
import LoginPage from "./pages/LoginPage";
import MyChallengesPage from "./pages/MyChallengesPage";
import NotFoundPage from "./pages/NotFoundPage";
import PlayPage from "./pages/PlayPage";
import PreviewPage from "./pages/PreviewPage";
import ProfilePage from "./pages/ProfilePage";

// Every page has its own URL. Everything except /login needs a signed-in player.
export default function App() {
  const { ready } = useAuth();
  if (!ready) return <p className="loading">Loading Code Riddler…</p>;

  return (
    <DraftProvider>
      <Routes>
        <Route element={<Layout />}>
          <Route path="/login" element={<LoginPage />} />
          <Route element={<ProtectedRoute />}>
            <Route index element={<HomePage />} />
            <Route path="solve" element={<BrowsePage />} />
            <Route path="solve/:challengeId" element={<PlayPage />} />
            <Route path="weekly/:weeklyId" element={<PlayPage />} />
            <Route path="create" element={<CreatePage />} />
            <Route path="create/preview" element={<PreviewPage />} />
            <Route path="challenges/:id/edit" element={<CreatePage />} />
            <Route path="my-challenges" element={<MyChallengesPage />} />
            <Route path="leaderboard" element={<LeaderboardPage />} />
            <Route path="profile" element={<ProfilePage />} />
            <Route path="*" element={<NotFoundPage />} />
          </Route>
        </Route>
      </Routes>
    </DraftProvider>
  );
}
