import React from "react";
import { BrowserRouter, Route, Routes, useLocation } from "react-router-dom";
import { StarfieldBackground } from "./components/CosmicBackground";
import { ErrorBoundary } from "./components/ErrorBoundary";
import { Footer } from "./components/Footer";
import { Navbar } from "./components/Navbar";
import { ApiModeProvider } from "./context/ApiModeContext";
import { ChatPage } from "./pages/ChatPage";
import { AboutPage } from "./pages/AboutPage";
import { ExplorePage } from "./pages/ExplorePage";
import { HomePage } from "./pages/HomePage";
import { MovieDetailsPage } from "./pages/MovieDetailsPage";
import { NotFoundPage } from "./pages/NotFoundPage";
import { QuestionnairePage } from "./pages/QuestionnairePage";
import { RecommendationResultsPage } from "./pages/RecommendationResultsPage";
import { SearchResultsPage } from "./pages/SearchResultsPage";
import { UniversePage } from "./pages/UniversePage";

function ScrollToTop() {
  const { pathname } = useLocation();
  React.useEffect(() => {
    window.scrollTo({ top: 0, behavior: "auto" });
  }, [pathname]);
  return null;
}

export function AppRoutes() {
  const { pathname } = useLocation();
  const showStars = pathname !== "/";
  return (
    <div className="nvm-shell">
      <ScrollToTop />
      <Navbar />
      <main className={showStars ? "nvm-main nvm-main--cosmic" : "nvm-main"}>
        {showStars && <StarfieldBackground mode={pathname === "/chat" || pathname === "/chat/" ? "chat" : "page"} />}
        <Routes>
          <Route path="/" element={<HomePage />} />
          <Route path="/explore" element={<ExplorePage />} />
          <Route path="/search" element={<SearchResultsPage />} />
          <Route path="/movie/:id" element={<MovieDetailsPage />} />
          <Route path="/find-movie" element={<QuestionnairePage />} />
          <Route path="/recommendations" element={<RecommendationResultsPage />} />
          <Route path="/universe" element={<UniversePage />} />
          <Route path="/universe/:seedId" element={<UniversePage />} />
          <Route path="/chat" element={<ChatPage />} />
          <Route path="/about" element={<AboutPage />} />
          <Route path="*" element={<NotFoundPage />} />
        </Routes>
      </main>
      <Footer />
    </div>
  );
}

export default function App() {
  return (
    <ErrorBoundary>
      <ApiModeProvider>
        <BrowserRouter>
          <AppRoutes />
        </BrowserRouter>
      </ApiModeProvider>
    </ErrorBoundary>
  );
}
