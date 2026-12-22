import React from "react";
import { GalaxyBackground } from "../components/CosmicBackground";
import { GenreMarquee } from "../components/GenreMarquee";
import { Link } from "react-router-dom";
import { ArrowRight, Compass, Network, Search, Sparkles } from "lucide-react";
import { BubbleField } from "../components/BubbleField";
import { CosmicLogo } from "../components/CosmicLogo";
import { CosmicParticleOrb } from "../components/CosmicParticleOrb";
import { GlassSearchBar } from "../components/GlassSearchBar";
import { MovieCard } from "../components/MovieCard";
import { EmptyState, ErrorState, MovieGridSkeleton } from "../components/StateFeedback";
import { useMovieApi } from "../context/ApiModeContext";
import { CATALOG_GENRES } from "../mocks/fixtures";
import type { Movie } from "../types/movie";

// A brighter base keeps entire letter shapes readable between animated bubbles.
const WORDMARK_COLORS = [
  "#6544b5", "#956dff", "#b8a4ff", "#d3c4ff", "#c77dff",
  "#ff70d6", "#6b91ff", "#e1d8ff", "#85e0ff", "#ff9bad",
];

const FEATURED_GENRES = ["Action", "Adventure", "Animation", "Science Fiction", "Drama", "Fantasy"];

export function HomePage() {
  const { api } = useMovieApi();
  const [pops, setPops] = React.useState(0);

  const [popular, setPopular] = React.useState<Movie[]>([]);
  const [popularLoading, setPopularLoading] = React.useState(true);
  const [popularError, setPopularError] = React.useState<string | null>(null);

  const [selectedGenre, setSelectedGenre] = React.useState<string>("Science Fiction");
  const [genreMovies, setGenreMovies] = React.useState<Movie[]>([]);
  const [genreLoading, setGenreLoading] = React.useState(true);
  const [genreError, setGenreError] = React.useState<string | null>(null);

  const loadPopular = React.useCallback(async () => {
    setPopularLoading(true);
    setPopularError(null);
    try {
      const res = await api.getPopularMovies(10);
      setPopular(res.results.slice(0, 5));
    } catch (err) {
      setPopularError(err instanceof Error ? err.message : "Failed to load popular movies.");
    } finally {
      setPopularLoading(false);
    }
  }, [api]);

  const loadGenre = React.useCallback(
    async (genre: string) => {
      setGenreLoading(true);
      setGenreError(null);
      try {
        const res = await api.getGenreRecommendations([genre], 5);
        setGenreMovies(res.results);
      } catch (err) {
        setGenreError(err instanceof Error ? err.message : "Failed to load genre collection.");
      } finally {
        setGenreLoading(false);
      }
    },
    [api]
  );

  React.useEffect(() => {
    loadPopular();
  }, [loadPopular]);

  React.useEffect(() => {
    loadGenre(selectedGenre);
  }, [selectedGenre, loadGenre]);

  return (
    <div>
      {/* Hero Section (Astronomy Club Dark Nebula + AI App Builder Glass Composer) */}
      <section className="nvm-hero nvm-home-hero">
        <GalaxyBackground />
        <div className="nvm-orbits" aria-hidden="true">
          <svg style={{ left: "44%", top: "-38%", width: "74vw", height: "74vw", minWidth: 480 }} viewBox="0 0 100 100" fill="none">
            <g className="nvm-orbit-spin">
              <circle cx="50" cy="50" r="49" stroke="currentColor" strokeWidth="0.16" />
              <circle cx="99" cy="50" r="1.1" fill="#ff4fd2" />
            </g>
          </svg>
          <svg style={{ left: "-20%", top: "24%", width: "52vw", height: "52vw", minWidth: 360 }} viewBox="0 0 100 100" fill="none">
            <g className="nvm-orbit-spin nvm-orbit-spin-rev">
              <circle cx="50" cy="50" r="49" stroke="currentColor" strokeWidth="0.22" />
              <circle cx="50" cy="1" r="1.3" fill="#7cd3ff" />
            </g>
          </svg>
        </div>

        <div className="nvm-container" style={{ position: "relative", zIndex: 2 }}>
          <div className="nvm-wm-wrap nvm-home-wordmark" title="Click cosmic bubbles to pop them">
            <BubbleField
              seed={2077}
              density={2.0}
              scale={0.46}
              colors={WORDMARK_COLORS}
              maskText="MOVIE UNIVERSE"
              onPop={() => setPops((p) => p + 1)}
            />
          </div>

          <div className="nvm-hero-grid">
            <div className="nvm-home-intro" style={{ display: "flex", flexDirection: "column", gap: 13, minWidth: 0 }}>
              <div style={{ display: "flex", flexWrap: "wrap", alignItems: "center", gap: 12 }}>
                <span className="nvm-hero-hint">
                  <i />
                  Interactive wordmark {pops > 0 ? `· ${pops} popped` : "· Click bubbles"}
                </span>
              </div>

              <h1 className="nvm-h1">
                One movie.
                <br />
                <span
                  style={{
                    background: "linear-gradient(120deg, #ffffff 10%, #b8a4ff 55%, #ff4fd2 95%)",
                    WebkitBackgroundClip: "text",
                    color: "transparent",
                  }}
                >
                  Endless connections.
                </span>
              </h1>

              <p className="nvm-lede" style={{ margin: 0 }}>
                Find a film by title, get recommendations for your mood, or explore the
                connections between your favorite movies.
              </p>

              <GlassSearchBar showQuickActions />

              <div style={{ display: "flex", flexWrap: "wrap", gap: 12, paddingTop: 4 }}>
                <Link to="/find-movie" className="nvm-btn nvm-btn-primary">
                  <Sparkles size={15} aria-hidden="true" />
                  Find My Movie
                  <ArrowRight size={14} aria-hidden="true" />
                </Link>
                <Link to="/universe/557" className="nvm-btn nvm-btn-outline">
                  <Network size={15} aria-hidden="true" />
                  Explore Movie Universe
                </Link>
              </div>
            </div>

            {/* Right Cosmic Universe Preview Card (Investing Platform Particle Orb + Nebula Card) */}
            <div
              className="nvm-glass nvm-home-orb-card"
              style={{
                padding: 18,
                display: "flex",
                flexDirection: "column",
                alignItems: "center",
                gap: 9,
                textAlign: "center",
              }}
            >
              <div
                style={{
                  width: "100%",
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "space-between",
                }}
              >
                <span className="nvm-mono" style={{ color: "var(--nvm-cyan)" }}>
                  Explore connections
                </span>
                <CosmicLogo size={28} />
              </div>

              <CosmicParticleOrb size={210} seed={557} />

              <p style={{ fontSize: 13.5, color: "var(--nvm-soft)", margin: 0, maxWidth: "36ch" }}>
                Choose a movie to explore its connections.
              </p>

              <div style={{ display: "flex", flexWrap: "wrap", justifyContent: "center", gap: 8 }}>
                {[
                  { id: 557, label: "Spider-Man" },
                  { id: 12, label: "Finding Nemo" },
                  { id: 862, label: "Toy Story" },
                  { id: 11, label: "Star Wars" },
                ].map((seed) => (
                  <Link
                    key={seed.id}
                    to={`/universe/${seed.id}`}
                    className="nvm-chip"
                    style={{ fontSize: 11, padding: "6px 12px" }}
                  >
                    <Network size={12} aria-hidden="true" />
                    {seed.label}
                  </Link>
                ))}
              </div>
            </div>
          </div>
        </div>
      </section>
      <GenreMarquee />

        {/* Popular Movie Collections */}
      {/* Popular Movie Collections */}
      <section className="nvm-section nvm-home-popular">
        <div className="nvm-container">
          <div className="nvm-section-head">
            <div>
              <h2 className="nvm-h2">Popular Movie Collections</h2>
            </div>
            <Link to="/explore" className="nvm-btn nvm-btn-outline">
              Browse Full Catalog
              <ArrowRight size={14} aria-hidden="true" />
            </Link>
          </div>

          {popularLoading && <MovieGridSkeleton count={5} />}
          {!popularLoading && popularError && (
            <ErrorState message={popularError} onRetry={loadPopular} />
          )}
          {!popularLoading && !popularError && popular.length === 0 && (
            <EmptyState
              title="No popular movies available"
              description="Try switching data source or refreshing the catalog."
            />
          )}
          {!popularLoading && !popularError && popular.length > 0 && (
            <div className="nvm-movie-grid">
              {popular.map((movie) => (
                <MovieCard key={movie.movie_id} movie={movie} />
              ))}
            </div>
          )}
        </div>
      </section>

      {/* Genre-Based Discovery */}
      <section className="nvm-section" style={{ paddingTop: 12 }}>
        <div className="nvm-container">
          <div className="nvm-section-head">
            <div>
              <h2 className="nvm-h2">Discover by Genre</h2>
            </div>
            <Link to="/explore" className="nvm-btn nvm-btn-ghost">
              All {CATALOG_GENRES.length} Genres
              <ArrowRight size={14} aria-hidden="true" />
            </Link>
          </div>

          <div
            role="group"
            aria-label="Filter movies by genre"
            style={{ display: "flex", flexWrap: "wrap", gap: 8, marginBottom: 24 }}
          >
            {FEATURED_GENRES.map((genre) => (
              <button
                key={genre}
                type="button"
                className="nvm-chip"
                aria-pressed={selectedGenre === genre}
                onClick={() => setSelectedGenre(genre)}
              >
                {genre}
              </button>
            ))}
          </div>

          {genreLoading && <MovieGridSkeleton count={5} />}
          {!genreLoading && genreError && (
            <ErrorState message={genreError} onRetry={() => loadGenre(selectedGenre)} />
          )}
          {!genreLoading && !genreError && genreMovies.length === 0 && (
            <EmptyState
              title={`No ${selectedGenre} titles found`}
              description="Pick another genre or launch the AI questionnaire."
            />
          )}
          {!genreLoading && !genreError && genreMovies.length > 0 && (
            <div className="nvm-movie-grid">
              {genreMovies.map((movie) => (
                <MovieCard key={movie.movie_id} movie={movie} />
              ))}
            </div>
          )}
        </div>
      </section>

      {/* How the Platform Works */}
      <section className="nvm-section" style={{ paddingTop: 12 }}>
        <div className="nvm-container">
          <div className="nvm-section-head">
            <div>
              <h2 className="nvm-h2">How Never Watch Movie Works</h2>
            </div>
          </div>

          <div
            style={{
              display: "grid",
              gridTemplateColumns: "repeat(auto-fit, minmax(min(260px, 100%), 1fr))",
              gap: 18,
            }}
          >
            {[
              {
                num: "01",
                icon: Search,
                title: "Find a movie",
                body: "Search by title, even when you only remember part of the name.",
                to: "/search?q=Spider-Man",
                cta: "Try Search",
              },
              {
                num: "02",
                icon: Sparkles,
                title: "Find My Movie",
                body: "Tell us what you enjoy. Get recommendations based on your preferences and see why they match.",
                to: "/find-movie",
                cta: "Start Questionnaire",
              },
              {
                num: "03",
                icon: Compass,
                title: "Movie Universe",
                body: "Explore related films in an interactive network and see what makes each connection meaningful.",
                to: "/universe/557",
                cta: "Open Graph",
              },
            ].map((step) => {
              const Icon = step.icon;
              return (
                <article
                  key={step.num}
                  className="nvm-glass"
                  style={{
                    padding: 24,
                    display: "flex",
                    flexDirection: "column",
                    gap: 12,
                  }}
                >
                  <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between" }}>
                    <div
                      style={{
                        width: 44,
                        height: 44,
                        borderRadius: 13,
                        display: "grid",
                        placeItems: "center",
                        background: "rgba(123, 77, 255, 0.2)",
                        border: "1px solid var(--nvm-line-strong)",
                        color: "var(--nvm-cyan)",
                      }}
                    >
                      <Icon size={20} aria-hidden="true" />
                    </div>
                  </div>
                  <h3 className="nvm-h3">{step.title}</h3>
                  <p style={{ color: "var(--nvm-soft)", fontSize: 14, margin: 0, flex: 1 }}>
                    {step.body}
                  </p>
                  <Link
                    to={step.to}
                    style={{
                      display: "inline-flex",
                      alignItems: "center",
                      gap: 6,
                      fontWeight: 700,
                      fontSize: 13,
                      color: "var(--nvm-accent-bright)",
                      marginTop: 4,
                    }}
                  >
                    {step.cta}
                    <ArrowRight size={14} aria-hidden="true" />
                  </Link>
                </article>
              );
            })}
          </div>
        </div>
      </section>

      <style>{`
        .nvm-home-hero {
          background: radial-gradient(ellipse at 78% 75%, #100a25 0%, transparent 58%), #03040c;
          padding: clamp(12px, 2vw, 24px) 0 clamp(24px, 3vw, 38px);
          border-bottom: 1px solid rgba(166, 136, 255, 0.12);
        }
        .nvm-home-hero .nvm-orbits { opacity: 0.35; }
        .nvm-home-hero .nvm-home-wordmark {
          height: clamp(62px, 9vw, 115px);
          margin-bottom: clamp(14px, 2vw, 24px);
          background: transparent;
        }
        .nvm-home-wordmark .nvm-bubble-canvas {
          filter: drop-shadow(0 0 1px #d6c7ff) drop-shadow(0 0 6px rgba(151, 113, 255, 0.26));
        }
        .nvm-home-hero .nvm-hero-grid { gap: clamp(18px, 3vw, 36px); }
        .nvm-home-intro .nvm-h1 {
          font-size: clamp(34px, 4.3vw, 58px);
          line-height: 1.05;
        }
        .nvm-home-intro .nvm-lede {
          font-size: clamp(14px, 1.4vw, 17px);
          line-height: 1.55;
          max-width: 62ch;
        }
        .nvm-home-orb-card { min-width: 0; }
        .nvm-home-popular { padding-top: clamp(24px, 3vw, 42px); }
        @media (min-width: 960px) {
          .nvm-home-hero .nvm-hero-grid { grid-template-columns: minmax(0, 1.35fr) minmax(0, 0.8fr); }
        }
        @media (max-width: 600px) {
          .nvm-home-hero .nvm-home-wordmark { height: 56px; }
          .nvm-home-hero .nvm-hero-grid { gap: 20px; }
          .nvm-home-intro .nvm-h1 { font-size: clamp(30px, 8vw, 42px); }
          .nvm-home-intro .nvm-btn { white-space: normal; }
        }
      `}</style>
    </div>
  );
}
