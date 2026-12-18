import React from "react";
import { Link } from "react-router-dom";
import { Flame, Sparkles } from "lucide-react";
import { MovieCard } from "../components/MovieCard";
import { EmptyState, ErrorState, MovieGridSkeleton } from "../components/StateFeedback";
import { useMovieApi } from "../context/ApiModeContext";
import { CATALOG_GENRES } from "../mocks/fixtures";
import type { Movie } from "../types/movie";

export function ExplorePage() {
  const { api } = useMovieApi();
  const [selectedGenres, setSelectedGenres] = React.useState<string[]>([]);
  const [movies, setMovies] = React.useState<Movie[]>([]);
  const [loading, setLoading] = React.useState(true);
  const [error, setError] = React.useState<string | null>(null);

  const loadMovies = React.useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res =
        selectedGenres.length === 0
          ? await api.getPopularMovies(20)
          : await api.getGenreRecommendations(selectedGenres, 20);
      setMovies(res.results);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load movies.");
    } finally {
      setLoading(false);
    }
  }, [api, selectedGenres]);

  React.useEffect(() => {
    loadMovies();
  }, [loadMovies]);

  const toggleGenre = (genre: string) => {
    setSelectedGenres((prev) =>
      prev.includes(genre) ? prev.filter((g) => g !== genre) : [...prev, genre]
    );
  };

  return (
    <div className="nvm-container nvm-section nvm-fade-up">
      <div className="nvm-section-head">
        <div>
          <span className="nvm-kicker" style={{ marginBottom: 10 }}>
            <span className="nvm-kicker-dot" />
            Catalog Explorer
          </span>
          <h1 className="nvm-h2">Explore Movies</h1>
          <p className="nvm-lede" style={{ marginTop: 8, marginBottom: 0 }}>
            Browse popular films or combine genres to surface top matches from the recommendation
            engine.
          </p>
        </div>
        <Link to="/find-movie" className="nvm-btn nvm-btn-primary">
          <Sparkles size={14} aria-hidden="true" />
          Tailored Questionnaire
        </Link>
      </div>

      <div
        className="nvm-glass"
        style={{ padding: 18, marginBottom: 28, display: "flex", flexWrap: "wrap", gap: 8, alignItems: "center" }}
      >
        <button
          type="button"
          className="nvm-chip"
          aria-pressed={selectedGenres.length === 0}
          onClick={() => setSelectedGenres([])}
        >
          <Flame size={13} aria-hidden="true" />
          Popular
        </button>
        {CATALOG_GENRES.map((genre) => (
          <button
            key={genre}
            type="button"
            className="nvm-chip"
            aria-pressed={selectedGenres.includes(genre)}
            onClick={() => toggleGenre(genre)}
          >
            {genre}
          </button>
        ))}
      </div>

      {loading && <MovieGridSkeleton count={10} />}
      {!loading && error && <ErrorState message={error} onRetry={loadMovies} />}
      {!loading && !error && movies.length === 0 && (
        <EmptyState
          title="No movies matched those genres"
          description="Try selecting fewer genres or return to Popular collections."
          action={
            <button
              type="button"
              className="nvm-btn nvm-btn-outline"
              onClick={() => setSelectedGenres([])}
            >
              Reset Filters
            </button>
          }
        />
      )}
      {!loading && !error && movies.length > 0 && (
        <>
          <div
            className="nvm-mono"
            style={{ color: "var(--nvm-muted)", marginBottom: 16 }}
          >
            Showing {movies.length} {selectedGenres.length ? `${selectedGenres.join(" + ")} ` : "Popular "}movies
          </div>
          <div className="nvm-movie-grid">
            {movies.map((movie) => (
              <MovieCard key={movie.movie_id} movie={movie} />
            ))}
          </div>
        </>
      )}
    </div>
  );
}
