import React from "react";
import { useNavigate } from "react-router-dom";
import { AlertCircle, ArrowRight, Film, Loader2, Search, Sparkles } from "lucide-react";
import { useMovieApi } from "../context/ApiModeContext";
import type { Movie } from "../types/movie";
import { formatRating, resolvePosterUrl } from "../utils/movieFormat";

const SAMPLE_PROMPTS = [
  "Search Spider-Man, Finding Nemo, Star Wars...",
  "Try Spider-Man (2002) or Interstellar...",
  "Search a title to launch its Movie Universe...",
  "Discover Toy Story, WALL·E, or 3 Idiots...",
];

export interface GlassSearchBarProps {
  initialQuery?: string;
  placeholder?: string;
  onSelectMovie?: (movie: Movie) => void;
  onSubmitSearch?: (query: string) => void;
  showQuickActions?: boolean;
  compact?: boolean;
  autoFocus?: boolean;
}

export function GlassSearchBar({
  initialQuery = "",
  placeholder,
  onSelectMovie,
  onSubmitSearch,
  showQuickActions = false,
  compact = false,
  autoFocus = false,
}: GlassSearchBarProps) {
  const { api } = useMovieApi();
  const navigate = useNavigate();

  const [query, setQuery] = React.useState(initialQuery);
  const [focused, setFocused] = React.useState(false);
  const [open, setOpen] = React.useState(false);
  const [loading, setLoading] = React.useState(false);
  const [error, setError] = React.useState<string | null>(null);
  const [results, setResults] = React.useState<Movie[]>([]);
  const [activeIndex, setActiveIndex] = React.useState(-1);
  const [typedText, setTypedText] = React.useState("");

  const containerRef = React.useRef<HTMLDivElement | null>(null);
  const inputRef = React.useRef<HTMLInputElement | null>(null);
  const listId = React.useId();

  React.useEffect(() => {
    setQuery(initialQuery);
  }, [initialQuery]);

  // Typing placeholder animation inspired by AI App Builder template
  React.useEffect(() => {
    if (placeholder || query) return;
    const reduced =
      typeof window.matchMedia === "function" &&
      window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (reduced) {
      setTypedText(SAMPLE_PROMPTS[0]);
      return;
    }

    let promptIdx = 0;
    let charIdx = 0;
    let deleting = false;
    let timer = 0;

    const tick = () => {
      const target = SAMPLE_PROMPTS[promptIdx];
      if (!deleting) {
        charIdx++;
        setTypedText(target.slice(0, charIdx));
        if (charIdx >= target.length) {
          deleting = true;
          timer = window.setTimeout(tick, 1800);
          return;
        }
        timer = window.setTimeout(tick, 34);
      } else {
        charIdx--;
        setTypedText(target.slice(0, charIdx));
        if (charIdx <= 0) {
          deleting = false;
          promptIdx = (promptIdx + 1) % SAMPLE_PROMPTS.length;
          timer = window.setTimeout(tick, 350);
          return;
        }
        timer = window.setTimeout(tick, 18);
      }
    };
    timer = window.setTimeout(tick, 400);
    return () => window.clearTimeout(timer);
  }, [placeholder, query]);

  // Debounced live search
  React.useEffect(() => {
    const trimmed = query.trim();
    if (!trimmed) {
      setResults([]);
      setLoading(false);
      setError(null);
      setActiveIndex(-1);
      return;
    }

    let cancelled = false;
    setLoading(true);
    setError(null);

    const timer = window.setTimeout(async () => {
      try {
        const res = await api.searchMovies(trimmed, 8);
        if (cancelled) return;
        setResults(res.results);
        setActiveIndex(-1);
      } catch (err) {
        if (cancelled) return;
        setResults([]);
        setError(err instanceof Error ? err.message : "Search failed");
      } finally {
        if (!cancelled) setLoading(false);
      }
    }, 240);

    return () => {
      cancelled = true;
      window.clearTimeout(timer);
    };
  }, [query, api]);

  // Click outside to close dropdown
  React.useEffect(() => {
    const onPointerDown = (e: PointerEvent) => {
      if (containerRef.current && !containerRef.current.contains(e.target as Node)) {
        setOpen(false);
      }
    };
    document.addEventListener("pointerdown", onPointerDown);
    return () => document.removeEventListener("pointerdown", onPointerDown);
  }, []);

  const handleSelect = (movie: Movie) => {
    setOpen(false);
    if (onSelectMovie) {
      onSelectMovie(movie);
    } else {
      navigate(`/movie/${movie.movie_id}`);
    }
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (open && activeIndex >= 0 && results[activeIndex]) {
      handleSelect(results[activeIndex]);
      return;
    }
    const trimmed = query.trim();
    if (!trimmed) {
      inputRef.current?.focus();
      return;
    }
    setOpen(false);
    if (onSubmitSearch) {
      onSubmitSearch(trimmed);
    } else {
      navigate(`/search?q=${encodeURIComponent(trimmed)}`);
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (!open && (e.key === "ArrowDown" || e.key === "ArrowUp")) {
      setOpen(true);
      return;
    }
    if (e.key === "Escape") {
      setOpen(false);
      setActiveIndex(-1);
      return;
    }
    if (!results.length) return;
    if (e.key === "ArrowDown") {
      e.preventDefault();
      setActiveIndex((prev) => (prev + 1) % results.length);
    } else if (e.key === "ArrowUp") {
      e.preventDefault();
      setActiveIndex((prev) => (prev <= 0 ? results.length - 1 : prev - 1));
    }
  };

  const onPointerMove = (e: React.PointerEvent<HTMLFormElement>) => {
    const r = e.currentTarget.getBoundingClientRect();
    e.currentTarget.style.setProperty("--mx", `${e.clientX - r.left}px`);
    e.currentTarget.style.setProperty("--my", `${e.clientY - r.top}px`);
  };

  const showDropdown = open && query.trim().length > 0;

  return (
    <div ref={containerRef} style={{ position: "relative", width: "100%" }}>
      <form
        className="nvm-composer"
        onSubmit={handleSubmit}
        onPointerMove={onPointerMove}
        role="search"
        aria-label="Search movies"
        style={compact ? { padding: "10px 14px", borderRadius: 18 } : undefined}
      >
        <div className="nvm-search-row">
          <Search
            size={20}
            style={{ color: "var(--nvm-accent-bright)", flexShrink: 0 }}
            aria-hidden="true"
          />
          <div className="nvm-search-input-wrap">
            <input
              ref={inputRef}
              type="search"
              className="nvm-search-input"
              value={query}
              autoFocus={autoFocus}
              aria-label="Search movies by title"
              aria-expanded={showDropdown}
              aria-controls={listId}
              aria-activedescendant={
                activeIndex >= 0 ? `${listId}-opt-${activeIndex}` : undefined
              }
              autoComplete="off"
              onFocus={() => {
                setFocused(true);
                if (query.trim()) setOpen(true);
              }}
              onBlur={() => setFocused(false)}
              onChange={(e) => {
                setQuery(e.target.value);
                setOpen(true);
              }}
              onKeyDown={handleKeyDown}
            />
            {!query && (
              <span className="nvm-search-ph" aria-hidden="true">
                {placeholder ?? typedText}
                {!focused && !placeholder && <span className="nvm-caret" />}
              </span>
            )}
          </div>
          {loading && (
            <Loader2
              size={18}
              style={{
                color: "var(--nvm-cyan)",
                animation: "nvm-spin 0.9s linear infinite",
                flexShrink: 0,
              }}
              aria-label="Searching movies"
            />
          )}
          <button
            type="submit"
            className="nvm-btn nvm-btn-primary"
            style={{
              padding: compact ? "9px 14px" : "10px 18px",
              fontSize: 12,
            }}
          >
            Search
            <ArrowRight size={14} aria-hidden="true" />
          </button>
        </div>

        {showQuickActions && (
          <div
            style={{
              display: "flex",
              flexWrap: "wrap",
              alignItems: "center",
              justifyContent: "space-between",
              gap: 10,
              marginTop: 12,
              paddingTop: 11,
              borderTop: "1px solid rgba(166, 136, 255, 0.14)",
            }}
          >
            <div style={{ display: "flex", flexWrap: "wrap", gap: 8 }}>
              {["Spider-Man", "Finding Nemo", "Star Wars", "Interstellar"].map((title) => (
                <button
                  key={title}
                  type="button"
                  className="nvm-btn-ghost"
                  style={{ fontSize: 12, padding: "5px 10px", borderRadius: 999 }}
                  onClick={() => {
                    setQuery(title);
                    setOpen(true);
                    inputRef.current?.focus();
                  }}
                >
                  {title}
                </button>
              ))}
            </div>
            <button
              type="button"
              onClick={() => navigate("/find-movie")}
              style={{
                display: "inline-flex",
                alignItems: "center",
                gap: 6,
                fontSize: 12,
                color: "var(--nvm-cyan)",
                fontWeight: 600,
              }}
            >
              <Sparkles size={13} aria-hidden="true" />
              Prefer AI Questionnaire?
            </button>
          </div>
        )}
      </form>

      {showDropdown && (
        <div
          id={listId}
          role="listbox"
          aria-label="Search suggestions"
          className="nvm-search-dropdown"
        >
          {loading && results.length === 0 && (
            <div style={{ padding: "14px 12px", color: "var(--nvm-muted)", fontSize: 13 }}>
              Scanning movie catalog...
            </div>
          )}

          {!loading && error && (
            <div
              style={{
                padding: "12px",
                display: "flex",
                alignItems: "center",
                gap: 8,
                color: "#fca5a5",
                fontSize: 13,
              }}
            >
              <AlertCircle size={16} aria-hidden="true" />
              <span>{error}</span>
            </div>
          )}

          {!loading && !error && results.length === 0 && (
            <div style={{ padding: "14px 12px", color: "var(--nvm-muted)", fontSize: 13 }}>
              No matching movies found for &ldquo;{query.trim()}&rdquo;. Press Enter for full search.
            </div>
          )}

          {results.map((movie, idx) => {
            const poster = resolvePosterUrl(movie.poster_url);
            return (
              <button
                key={movie.movie_id}
                id={`${listId}-opt-${idx}`}
                type="button"
                role="option"
                aria-selected={activeIndex === idx}
                data-active={activeIndex === idx}
                className="nvm-search-option"
                onMouseEnter={() => setActiveIndex(idx)}
                onClick={() => handleSelect(movie)}
              >
                <div
                  style={{
                    width: 36,
                    height: 52,
                    borderRadius: 7,
                    overflow: "hidden",
                    background: "var(--nvm-surface-2)",
                    flexShrink: 0,
                    display: "grid",
                    placeItems: "center",
                  }}
                >
                  {poster ? (
                    <img
                      src={poster}
                      alt=""
                      style={{ width: "100%", height: "100%", objectFit: "cover" }}
                    />
                  ) : (
                    <Film size={16} style={{ color: "var(--nvm-muted)" }} />
                  )}
                </div>
                <div style={{ minWidth: 0, flex: 1 }}>
                  <div
                    style={{
                      fontWeight: 600,
                      fontSize: 14,
                      color: "var(--nvm-ink)",
                      whiteSpace: "nowrap",
                      overflow: "hidden",
                      textOverflow: "ellipsis",
                    }}
                  >
                    {movie.title}
                  </div>
                  <div style={{ fontSize: 12, color: "var(--nvm-muted)" }}>
                    {movie.release_year ?? "N/A"} · {movie.genres.slice(0, 2).join(", ") || "Cinema"}
                  </div>
                </div>
                <span className="nvm-mono" style={{ color: "#ffd23f", fontSize: 11 }}>
                  ★ {formatRating(movie.vote_average)}
                </span>
              </button>
            );
          })}
        </div>
      )}
    </div>
  );
}
