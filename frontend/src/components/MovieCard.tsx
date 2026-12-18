import React from "react";
import { Link } from "react-router-dom";
import { Film, Network, Star } from "lucide-react";
import type { Movie } from "../types/movie";
import {
  formatRating,
  formatRuntime,
  resolvePosterUrl,
} from "../utils/movieFormat";

export function MoviePosterFallback({
  title,
  genre,
}: {
  title: string;
  genre?: string;
}) {
  return (
    <div
      style={{
        width: "100%",
        height: "100%",
        display: "flex",
        flexDirection: "column",
        alignItems: "center",
        justifyContent: "center",
        gap: 10,
        padding: 18,
        textAlign: "center",
        background:
          "radial-gradient(circle at 30% 25%, rgba(166, 136, 255, 0.28), transparent 60%), linear-gradient(155deg, #10133a, #060718)",
      }}
    >
      <div
        style={{
          width: 48,
          height: 48,
          borderRadius: 14,
          display: "grid",
          placeItems: "center",
          border: "1px solid rgba(166,136,255,0.35)",
          background: "rgba(123,77,255,0.16)",
        }}
      >
        <Film
          size={22}
          style={{ color: "var(--nvm-accent-bright)" }}
        />
      </div>

      <span
        style={{
          fontFamily: "var(--nvm-display)",
          fontWeight: 700,
          fontSize: 14,
          color: "var(--nvm-ink)",
          lineHeight: 1.2,
        }}
      >
        {title}
      </span>

      {genre && (
        <span
          className="nvm-mono"
          style={{
            fontSize: 10,
            color: "var(--nvm-muted)",
          }}
        >
          {genre}
        </span>
      )}
    </div>
  );
}

export function MovieCard({
  movie,
  matchScore,
  badgeLabel,
}: {
  movie: Movie;
  matchScore?: number;
  badgeLabel?: string;
}) {
  const posterUrl = resolvePosterUrl(movie.poster_url);

  // Track the failed URL instead of permanently disabling the image.
  const [failedPosterUrl, setFailedPosterUrl] =
    React.useState<string | null>(null);

  const canShowPoster =
    Boolean(posterUrl) && posterUrl !== failedPosterUrl;

  return (
    <article className="nvm-movie-card">
      <div className="nvm-poster-box">
        <Link
          to={`/movie/${movie.movie_id}`}
          aria-label={`View details for ${movie.title}`}
          style={{
            display: "block",
            width: "100%",
            height: "100%",
          }}
        >
          {canShowPoster && posterUrl ? (
            <img
              key={posterUrl}
              src={posterUrl}
              alt={`${movie.title} poster`}
              className="nvm-poster-img"
              loading="lazy"
              decoding="async"
              onError={() => setFailedPosterUrl(posterUrl)}
              onLoad={() => setFailedPosterUrl(null)}
            />
          ) : (
            <MoviePosterFallback
              title={movie.title}
              genre={movie.genres[0]}
            />
          )}
        </Link>

        <div className="nvm-rating-badge" title="TMDB Rating">
          <Star
            size={11}
            fill="#ffd23f"
            stroke="#ffd23f"
            aria-hidden="true"
          />
          <span>{formatRating(movie.vote_average)}</span>
        </div>

        {typeof matchScore === "number" && (
          <div
            style={{
              position: "absolute",
              top: 10,
              left: 10,
              padding: "4px 9px",
              borderRadius: 999,
              background:
                "linear-gradient(135deg, rgba(123,77,255,0.92), rgba(255,79,210,0.92))",
              color: "#fff",
              fontFamily: "var(--nvm-mono)",
              fontSize: 10.5,
              fontWeight: 700,
            }}
          >
            {badgeLabel ??
              `${Math.round(matchScore * 100)}% Match`}
          </div>
        )}

        <div className="nvm-poster-overlay">
          {movie.overview && (
            <p
              style={{
                fontSize: 12,
                color: "var(--nvm-soft)",
                lineHeight: 1.45,
                display: "-webkit-box",
                WebkitLineClamp: 3,
                WebkitBoxOrient: "vertical",
                overflow: "hidden",
                margin: 0,
              }}
            >
              {movie.overview}
            </p>
          )}

          <div style={{ display: "flex", gap: 8 }}>
            <Link
              to={`/movie/${movie.movie_id}`}
              className="nvm-btn nvm-btn-primary"
              style={{
                flex: 1,
                padding: "9px 10px",
                fontSize: 11,
              }}
            >
              Details
            </Link>

            <Link
              to={`/universe/${movie.movie_id}`}
              className="nvm-btn nvm-btn-outline"
              style={{
                padding: "9px 11px",
                fontSize: 11,
              }}
              title={`Explore ${movie.title} in Movie Universe`}
            >
              <Network size={13} aria-hidden="true" />
              Graph
            </Link>
          </div>
        </div>
      </div>

      <div className="nvm-card-body">
        <div
          style={{
            display: "flex",
            alignItems: "baseline",
            justifyContent: "space-between",
            gap: 8,
          }}
        >
          <Link
            to={`/movie/${movie.movie_id}`}
            style={{
              fontFamily: "var(--nvm-display)",
              fontWeight: 700,
              fontSize: 15.5,
              lineHeight: 1.2,
              color: "var(--nvm-ink)",
            }}
          >
            {movie.title}
          </Link>
        </div>

        <div
          className="nvm-mono"
          style={{
            fontSize: 10.5,
            color: "var(--nvm-muted)",
          }}
        >
          {movie.release_year ?? "Year N/A"} ·{" "}
          {formatRuntime(movie.runtime)}
        </div>

        <div
          style={{
            display: "flex",
            flexWrap: "wrap",
            gap: 5,
            marginTop: "auto",
            paddingTop: 4,
          }}
        >
          {movie.genres.slice(0, 2).map((genre) => (
            <span key={genre} className="nvm-genre-pill">
              {genre}
            </span>
          ))}
        </div>
      </div>
    </article>
  );
}