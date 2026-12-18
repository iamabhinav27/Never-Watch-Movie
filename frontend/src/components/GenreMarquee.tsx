const GENRES = [
  "Action",
  "Adventure",
  "Animation",
  "Comedy",
  "Drama",
  "Fantasy",
  "Science Fiction",
  "Mystery",
  "Romance",
  "Thriller",
];

export function GenreMarquee() {
  return (
    <section className="genre-marquee" aria-label="Movie genres">
      <style>{`
        .genre-marquee {
          width: 100%;
          overflow: hidden;
          background: #080710;
          border-top: 1px solid rgba(166,136,255,0.12);
          border-bottom: 1px solid rgba(166,136,255,0.12);
          padding: 25px 0;
          margin: 15px 0;
          mask-image: linear-gradient(
            to right,
            transparent,
            black 8%,
            black 92%,
            transparent
          );
        }

        .genre-marquee-track {
          display: flex;
          width: max-content;
          animation: genre-scroll 32s linear infinite;
        }

        .genre-marquee-group {
          display: flex;
          align-items: center;
          flex-shrink: 0;
          gap: 65px;
          padding-right: 65px;
        }

        .genre-marquee-word {
          font-family: var(--nvm-display, sans-serif);
          font-size: clamp(38px, 5vw, 80px);
          font-weight: 800;
          line-height: 1.3;
          white-space: nowrap;
          color: transparent;
          -webkit-text-stroke: 1.5px #b69af5;
          cursor: default;
          transition: color 0.25s ease, text-shadow 0.25s ease;
        }

        .genre-marquee-word:hover {
          color: #c4a5ff;
          text-shadow: 0 0 25px rgba(166,136,255,0.45);
        }

        .genre-marquee:hover .genre-marquee-track {
          animation-play-state: paused;
        }

        @keyframes genre-scroll {
          from {
            transform: translateX(0);
          }
          to {
            transform: translateX(-50%);
          }
        }

        @media (max-width: 600px) {
          .genre-marquee {
            padding: 16px 0;
          }

          .genre-marquee-group {
            gap: 35px;
            padding-right: 35px;
          }
        }

        @media (prefers-reduced-motion: reduce) {
          .genre-marquee {
            overflow-x: auto;
          }

          .genre-marquee-track {
            animation: none;
          }
        }
      `}</style>

      <div className="genre-marquee-track">
        {[0, 1].map((group) => (
          <div
            className="genre-marquee-group"
            key={group}
            aria-hidden={group === 1}
          >
            {GENRES.map((genre) => (
              <span className="genre-marquee-word" key={genre}>
                {genre}
              </span>
            ))}
          </div>
        ))}
      </div>
    </section>
  );
}