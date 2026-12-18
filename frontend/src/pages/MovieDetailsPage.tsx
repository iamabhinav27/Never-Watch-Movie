import React from "react";
import { Link, useParams } from "react-router-dom";
import { ArrowLeft, Calendar, Clock, Globe, Network, Shield, Star, Users } from "lucide-react";
import { MovieCard, MoviePosterFallback } from "../components/MovieCard";
import { EmptyState, ErrorState, MovieGridSkeleton } from "../components/StateFeedback";
import { useMovieApi } from "../context/ApiModeContext";
import type { Movie, RecommendedMovie } from "../types/movie";
import {
  formatCertification,
  formatLanguage,
  formatRating,
  formatRuntime,
  formatVoteCount,
  resolveBackdropUrl,
  resolvePosterUrl,
} from "../utils/movieFormat";

export function MovieDetailsPage() {
  const { id } = useParams<{ id: string }>();
  const movieId = Number(id);
  const { api } = useMovieApi();

  const [movie, setMovie] = React.useState<Movie | null>(null);
  const [similar, setSimilar] = React.useState<RecommendedMovie[]>([]);
  const [loading, setLoading] = React.useState(true);
  const [similarLoading, setSimilarLoading] = React.useState(true);
  const [error, setError] = React.useState<string | null>(null);
  const [posterErr, setPosterErr] = React.useState(false);

  const loadData = React.useCallback(async () => {
    if (!Number.isFinite(movieId) || movieId <= 0) {
      setError("Invalid movie ID.");
      setLoading(false);
      return;
    }
    setLoading(true);
    setSimilarLoading(true);
    setError(null);
    setPosterErr(false);

    try {
      const details = await api.getMovieDetails(movieId);
      setMovie(details);
      setLoading(false);

      try {
        const simRes = await api.getSimilarMovies(movieId, 10);
        setSimilar(simRes.results);
      } catch {
        setSimilar([]);
      } finally {
        setSimilarLoading(false);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load movie details.");
      setLoading(false);
      setSimilarLoading(false);
    }
  }, [api, movieId]);

  React.useEffect(() => {
    loadData();
  }, [loadData]);

  if (loading) {
    return (
      <div className="nvm-container nvm-section">
        <div className="nvm-skeleton" style={{ height: 340, borderRadius: 24, marginBottom: 28 }} />
        <MovieGridSkeleton count={5} />
      </div>
    );
  }

  if (error || !movie) {
    return (
      <div className="nvm-container nvm-section">
        <ErrorState
          title="Movie Unavailable"
          message={error ?? "Movie could not be found."}
          onRetry={loadData}
        />
        <div style={{ marginTop: 18 }}>
          <Link to="/explore" className="nvm-btn nvm-btn-outline">
            <ArrowLeft size={14} /> Back to Explore
          </Link>
        </div>
      </div>
    );
  }

  const posterUrl = resolvePosterUrl(movie.poster_url);
  const backdropUrl = resolveBackdropUrl(movie.backdrop_path);
  const cert = formatCertification(movie);

  return (
    <div className="nvm-fade-up">
      {/* Backdrop Hero */}
      <section
        style={{
          position: "relative",
          borderBottom: "1px solid var(--nvm-line)",
          overflow: "hidden",
        }}
      >
        {backdropUrl && (
          <div
            aria-hidden="true"
            style={{
              position: "absolute",
              inset: 0,
              backgroundImage: `url(${backdropUrl})`,
              backgroundSize: "cover",
              backgroundPosition: "center",
              opacity: 0.22,
              filter: "blur(6px)",
              transform: "scale(1.06)",
            }}
          />
        )}
        <div
          aria-hidden="true"
          style={{
            position: "absolute",
            inset: 0,
            background:
              "linear-gradient(180deg, rgba(6,7,24,0.68) 0%, rgba(6,7,24,0.92) 72%, var(--nvm-bg) 100%)",
          }}
        />

        <div className="nvm-container nvm-section" style={{ position: "relative", zIndex: 2 }}>
          <Link
            to="/explore"
            className="nvm-btn-ghost"
            style={{ display: "inline-flex", alignItems: "center", gap: 6, marginBottom: 24, fontSize: 13 }}
          >
            <ArrowLeft size={14} /> Back to Explore
          </Link>

          <div
            style={{
              display: "grid",
              gridTemplateColumns: "minmax(0, 260px) minmax(0, 1fr)",
              gap: "clamp(24px, 4vw, 48px)",
              alignItems: "start",
            }}
            className="nvm-details-grid"
          >
            {/* Poster */}
            <div
              style={{
                borderRadius: 22,
                overflow: "hidden",
                aspectRatio: "2 / 3",
                border: "1px solid var(--nvm-line-strong)",
                boxShadow: "0 28px 60px -20px rgba(0,0,0,0.8)",
                background: "var(--nvm-surface)",
              }}
            >
              {posterUrl && !posterErr ? (
                <img
                  src={posterUrl}
                  alt={`${movie.title} poster`}
                  style={{ width: "100%", height: "100%", objectFit: "cover" }}
                  onError={() => setPosterErr(true)}
                />
              ) : (
                <MoviePosterFallback title={movie.title} genre={movie.genres[0]} />
              )}
            </div>

            {/* Metadata */}
            <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
              <div style={{ display: "flex", flexWrap: "wrap", gap: 8 }}>
                {movie.genres.map((g) => (
                  <span key={g} className="nvm-genre-pill">
                    {g}
                  </span>
                ))}
                {cert && (
                  <span
                    className="nvm-mono"
                    style={{
                      display: "inline-flex",
                      alignItems: "center",
                      gap: 5,
                      padding: "3px 10px",
                      borderRadius: 999,
                      border: "1px solid rgba(124,211,255,0.35)",
                      color: "var(--nvm-cyan)",
                    }}
                  >
                    <Shield size={11} /> {cert}
                  </span>
                )}
              </div>

              <div>
                <h1 className="nvm-h1" style={{ fontSize: "clamp(30px, 4vw, 54px)" }}>
                  {movie.title}
                </h1>
                {movie.original_title && movie.original_title !== movie.title && (
                  <p className="nvm-mono" style={{ color: "var(--nvm-muted)", marginTop: 8 }}>
                    Original Title: {movie.original_title}
                  </p>
                )}
                {movie.tagline && (
                  <p
                    style={{
                      fontStyle: "italic",
                      color: "var(--nvm-accent-bright)",
                      fontSize: 16,
                      marginTop: 8,
                    }}
                  >
                    &ldquo;{movie.tagline}&rdquo;
                  </p>
                )}
              </div>

              <div
                style={{
                  display: "flex",
                  flexWrap: "wrap",
                  gap: 18,
                  padding: "14px 18px",
                  borderRadius: 16,
                  background: "rgba(18, 21, 56, 0.72)",
                  border: "1px solid var(--nvm-line)",
                }}
              >
                <span style={{ display: "inline-flex", alignItems: "center", gap: 7, fontSize: 14 }}>
                  <Star size={16} fill="#ffd23f" stroke="#ffd23f" />
                  <strong>{formatRating(movie.vote_average)}</strong>
                  <span style={{ color: "var(--nvm-muted)" }}>
                    ({formatVoteCount(movie.vote_count)})
                  </span>
                </span>
                <span style={{ display: "inline-flex", alignItems: "center", gap: 7, fontSize: 14 }}>
                  <Calendar size={15} style={{ color: "var(--nvm-cyan)" }} />
                  {movie.release_year ?? "Year N/A"}
                </span>
                <span style={{ display: "inline-flex", alignItems: "center", gap: 7, fontSize: 14 }}>
                  <Clock size={15} style={{ color: "var(--nvm-magenta)" }} />
                  {formatRuntime(movie.runtime)}
                </span>
                <span style={{ display: "inline-flex", alignItems: "center", gap: 7, fontSize: 14 }}>
                  <Globe size={15} style={{ color: "var(--nvm-accent-bright)" }} />
                  {formatLanguage(movie.original_language)}
                </span>
              </div>

              <div>
                <h2 className="nvm-mono" style={{ color: "var(--nvm-muted)", marginBottom: 6 }}>
                  Overview
                </h2>
                <p className="nvm-lede" style={{ margin: 0, maxWidth: "68ch" }}>
                  {movie.overview || "No overview metadata is available for this movie."}
                </p>
              </div>

              <div
                style={{
                  display: "grid",
                  gridTemplateColumns: "repeat(auto-fit, minmax(220px, 1fr))",
                  gap: 16,
                }}
              >
                <div className="nvm-glass" style={{ padding: 16, borderRadius: 16 }}>
                  <div className="nvm-mono" style={{ color: "var(--nvm-muted)", marginBottom: 6 }}>
                    Directors
                  </div>
                  <div style={{ fontWeight: 600, fontSize: 14 }}>
                    {movie.directors.length ? movie.directors.join(", ") : "Not listed"}
                  </div>
                </div>
                <div className="nvm-glass" style={{ padding: 16, borderRadius: 16 }}>
                  <div
                    className="nvm-mono"
                    style={{
                      color: "var(--nvm-muted)",
                      marginBottom: 6,
                      display: "flex",
                      alignItems: "center",
                      gap: 6,
                    }}
                  >
                    <Users size={12} /> Lead Cast
                  </div>
                  <div style={{ fontWeight: 500, fontSize: 14, color: "var(--nvm-soft)" }}>
                    {movie.cast.length ? movie.cast.slice(0, 5).join(", ") : "Cast unavailable"}
                  </div>
                </div>
              </div>

              <div style={{ display: "flex", flexWrap: "wrap", gap: 12, paddingTop: 6 }}>
                <Link to={`/universe/${movie.movie_id}`} className="nvm-btn nvm-btn-primary">
                  <Network size={15} aria-hidden="true" />
                  Explore Movie Universe
                </Link>
                <Link
                  to="/find-movie"
                  className="nvm-btn nvm-btn-outline"
                  state={{ favoriteMovie: movie }}
                >
                  Use as Favorite in Questionnaire
                </Link>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Similar Movies */}
      <section className="nvm-container nvm-section">
        <div className="nvm-section-head">
          <div>
            <span className="nvm-kicker" style={{ marginBottom: 8 }}>
              <span className="nvm-kicker-dot" />
              Semantic + Metadata Neighbors
            </span>
            <h2 className="nvm-h2">Similar Movie Recommendations</h2>
          </div>
          <Link to={`/universe/${movie.movie_id}`} className="nvm-btn nvm-btn-outline">
            Open Full Graph
          </Link>
        </div>

        {similarLoading && <MovieGridSkeleton count={5} />}
        {!similarLoading && similar.length === 0 && (
          <EmptyState
            title="No similar recommendations returned"
            description="No eligible neighbors met the similarity threshold for this title."
          />
        )}
        {!similarLoading && similar.length > 0 && (
          <div className="nvm-movie-grid">
            {similar.map((item) => (
              <MovieCard
                key={item.movie_id}
                movie={item}
                matchScore={item.score}
                badgeLabel={`${(item.score * 100).toFixed(0)}% Sim`}
              />
            ))}
          </div>
        )}
      </section>

      <style>{`
        @media (max-width: 760px) {
          .nvm-details-grid {
            grid-template-columns: 1fr !important;
          }
        }
      `}</style>
    </div>
  );
}
