import React from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { Edit3, Network, Sparkles } from "lucide-react";
import { MovieCard } from "../components/MovieCard";
import { EmptyState } from "../components/StateFeedback";
import type { RecommendationListResponse } from "../types/movie";
import type { QuestionnaireDraft } from "./QuestionnairePage";

interface ResultsState {
  draft: QuestionnaireDraft;
  response: RecommendationListResponse;
}

export function RecommendationResultsPage() {
  const location = useLocation();
  const navigate = useNavigate();
  const [expandedId, setExpandedId] = React.useState<number | null>(null);

  const state = React.useMemo<ResultsState | null>(() => {
    const navState = location.state as ResultsState | null;
    if (navState?.response) return navState;
    try {
      const saved = window.sessionStorage.getItem("nvm_last_recommendations");
      if (saved) return JSON.parse(saved) as ResultsState;
    } catch {
      // ignore
    }
    return null;
  }, [location.state]);

  if (!state) {
    return (
      <div className="nvm-container nvm-section">
        <EmptyState
          title="No questionnaire recommendations yet"
          description="Complete the 8-category AI discovery questionnaire to see ranked matches and preference explanations."
          action={
            <Link to="/find-movie" className="nvm-btn nvm-btn-primary">
              <Sparkles size={14} /> Start Questionnaire
            </Link>
          }
        />
      </div>
    );
  }

  const { draft, response } = state;

  const activeChips: string[] = [
    ...draft.genres,
    ...draft.moods,
    ...(draft.storyline.trim() ? [`Story: "${draft.storyline.trim().slice(0, 36)}"`] : []),
    ...(draft.minRuntime || draft.maxRuntime
      ? [`${draft.minRuntime ?? 0}–${draft.maxRuntime ?? "∞"}m`]
      : []),
    ...(draft.minYear || draft.maxYear ? [`${draft.minYear ?? ""}–${draft.maxYear ?? ""}`] : []),
    ...draft.languages.map((l) => l.toUpperCase()),
    ...(draft.minRating !== null ? [`Rating ≥ ${draft.minRating}`] : []),
    ...(draft.favoriteMovie ? [`Anchor: ${draft.favoriteMovie.title}`] : []),
  ];

  return (
    <div className="nvm-container nvm-section nvm-fade-up">
      <div className="nvm-section-head">
        <div>
          <span className="nvm-kicker" style={{ marginBottom: 10 }}>
            <span className="nvm-kicker-dot" />
            Phase 1 Results
          </span>
          <h1 className="nvm-h2">Your Ranked Movie Matches</h1>
          <p className="nvm-lede" style={{ marginTop: 6, marginBottom: 0 }}>
            Returned {response.count} eligible {response.count === 1 ? "movie" : "movies"} ranked
            by backend preference score.
          </p>
        </div>
        <button
          type="button"
          className="nvm-btn nvm-btn-outline"
          onClick={() => navigate("/find-movie", { state: { draft } })}
        >
          <Edit3 size={14} />
          Edit Preferences
        </button>
      </div>

      {activeChips.length > 0 && (
        <div style={{ display: "flex", flexWrap: "wrap", gap: 8, marginBottom: 24 }}>
          {activeChips.map((chip, i) => (
            <span key={i} className="nvm-genre-pill">
              {chip}
            </span>
          ))}
        </div>
      )}

      {response.results.length === 0 ? (
        <EmptyState
          title="No movies satisfied all active filters"
          description="Try relaxing your runtime, year, language, or minimum rating filters."
          action={
            <button
              type="button"
              className="nvm-btn nvm-btn-primary"
              onClick={() => navigate("/find-movie", { state: { draft } })}
            >
              <Edit3 size={14} /> Adjust Preferences
            </button>
          }
        />
      ) : (
        <div style={{ display: "grid", gap: 22 }}>
          <div className="nvm-movie-grid">
            {response.results.map((movie) => (
              <div key={movie.movie_id} style={{ display: "flex", flexDirection: "column", gap: 10 }}>
                <MovieCard
                  movie={movie}
                  matchScore={movie.score}
                  badgeLabel={`${Math.round(movie.score * 100)}% Match`}
                />
                <div
                  className="nvm-glass"
                  style={{
                    padding: "12px 14px",
                    borderRadius: 16,
                    display: "grid",
                    gap: 8,
                  }}
                >
                  <div
                    style={{
                      display: "flex",
                      justifyContent: "space-between",
                      alignItems: "center",
                      fontSize: 12,
                    }}
                  >
                    <span className="nvm-mono" style={{ color: "var(--nvm-cyan)" }}>
                      Score: {movie.score.toFixed(3)}
                    </span>
                    {typeof movie.preference_relevance === "number" && (
                      <span className="nvm-mono" style={{ color: "var(--nvm-soft)" }}>
                        Pref Rel: {(movie.preference_relevance * 100).toFixed(0)}%
                      </span>
                    )}
                  </div>

                  {movie.contributions && (
                    <>
                      <button
                        type="button"
                        className="nvm-btn-ghost"
                        style={{ fontSize: 11.5, padding: "6px 10px", textAlign: "center" }}
                        onClick={() =>
                          setExpandedId((cur) => (cur === movie.movie_id ? null : movie.movie_id))
                        }
                      >
                        {expandedId === movie.movie_id
                          ? "Hide Score Breakdown"
                          : "View Score Breakdown"}
                      </button>

                      {expandedId === movie.movie_id && (
                        <div style={{ display: "grid", gap: 6, paddingTop: 4 }}>
                          {Object.entries(movie.contributions).map(([key, c]) => (
                            <div key={key} style={{ fontSize: 11.5 }}>
                              <div
                                style={{
                                  display: "flex",
                                  justifyContent: "space-between",
                                  color: "var(--nvm-soft)",
                                }}
                              >
                                <span style={{ textTransform: "capitalize" }}>
                                  {key.replace("_", " ")}
                                </span>
                                <span className="nvm-mono" style={{ fontSize: 10 }}>
                                  {(c.score * 100).toFixed(0)}% × {(c.weight * 100).toFixed(0)}%
                                </span>
                              </div>
                              <div
                                style={{
                                  height: 4,
                                  borderRadius: 99,
                                  background: "rgba(255,255,255,0.08)",
                                  marginTop: 3,
                                }}
                              >
                                <div
                                  style={{
                                    width: `${Math.min(100, c.score * 100)}%`,
                                    height: "100%",
                                    borderRadius: 99,
                                    background: "linear-gradient(90deg, #7b4dff, #ff4fd2)",
                                  }}
                                />
                              </div>
                            </div>
                          ))}
                        </div>
                      )}
                    </>
                  )}

                  <Link
                    to={`/universe/${movie.movie_id}`}
                    className="nvm-btn nvm-btn-outline"
                    style={{ padding: "8px 12px", fontSize: 11 }}
                  >
                    <Network size={13} /> Explore Graph
                  </Link>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
