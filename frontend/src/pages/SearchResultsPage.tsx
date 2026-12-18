import React from "react";
import { Link, useSearchParams } from "react-router-dom";
import { Sparkles } from "lucide-react";
import { GlassSearchBar } from "../components/GlassSearchBar";
import { MovieCard } from "../components/MovieCard";
import { EmptyState, ErrorState, MovieGridSkeleton } from "../components/StateFeedback";
import { useMovieApi } from "../context/ApiModeContext";
import type { Movie } from "../types/movie";

export function SearchResultsPage() {
  const { api } = useMovieApi();
  const [searchParams, setSearchParams] = useSearchParams();
  const query = searchParams.get("q") ?? "";

  const [results, setResults] = React.useState<Movie[]>([]);
  const [loading, setLoading] = React.useState(false);
  const [error, setError] = React.useState<string | null>(null);

  const runSearch = React.useCallback(
    async (q: string) => {
      const trimmed = q.trim();
      if (!trimmed) {
        setResults([]);
        setLoading(false);
        setError(null);
        return;
      }
      setLoading(true);
      setError(null);
      try {
        const res = await api.searchMovies(trimmed, 20);
        // Preserve backend ranking & count strictly without synthetic fallback results
        setResults(res.results);
      } catch (err) {
        setError(err instanceof Error ? err.message : "Search request failed.");
      } finally {
        setLoading(false);
      }
    },
    [api]
  );

  React.useEffect(() => {
    runSearch(query);
  }, [query, runSearch]);

  return (
    <div className="nvm-container nvm-section nvm-fade-up">
      <div style={{ maxWidth: 780, marginBottom: 32 }}>
        <span className="nvm-kicker" style={{ marginBottom: 10 }}>
          <span className="nvm-kicker-dot" />
          Catalog Search
        </span>
        <h1 className="nvm-h2" style={{ marginBottom: 16 }}>
          Search Results
        </h1>
        <GlassSearchBar
          initialQuery={query}
          onSubmitSearch={(next) => setSearchParams({ q: next })}
        />
      </div>

      {!query.trim() && (
        <EmptyState
          title="Enter a movie title to search"
          description="Try exact titles like Spider-Man, Finding Nemo, Star Wars, or include a release year like Spider-Man (2002)."
        />
      )}

      {query.trim() && loading && <MovieGridSkeleton count={6} />}

      {query.trim() && !loading && error && (
        <ErrorState message={error} onRetry={() => runSearch(query)} />
      )}

      {query.trim() && !loading && !error && results.length === 0 && (
        <EmptyState
          title={`No catalog matches for "${query}"`}
          description="The backend prioritizes exact title matches when found and enforces regional eligibility. Try another title or use the AI Questionnaire."
          action={
            <Link to="/find-movie" className="nvm-btn nvm-btn-primary">
              <Sparkles size={14} aria-hidden="true" />
              Try Find My Movie
            </Link>
          }
        />
      )}

      {query.trim() && !loading && !error && results.length > 0 && (
        <>
          <p className="nvm-mono" style={{ color: "var(--nvm-muted)", marginBottom: 18 }}>
            {results.length} {results.length === 1 ? "result" : "results"} for &ldquo;{query}&rdquo;
          </p>
          <div className="nvm-movie-grid">
            {results.map((movie) => (
              <MovieCard key={movie.movie_id} movie={movie} />
            ))}
          </div>
        </>
      )}
    </div>
  );
}
