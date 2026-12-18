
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
    <section className="genre-marquee" aria-hidden="true">
      <div className="genre-marquee-track">
        {[0, 1].map((group) => (
          <div className="genre-marquee-group" key={group}>
            {GENRES.map((genre) => (
              <span className="genre-marquee-word" key={genre}>
                {genre}
              </span>
            ))}
          </div>
        ))}
      </div>

      <style>{`
        .genre-marquee {
          overflow: hidden;
          background: #080710;
          padding: 26px 0;
          border-top: 1px solid #282237;
          border-bottom: 1px solid #282237;
          mask-image: linear-gradient(
            90deg,
            transparent,
            black 7%,
            black 93%,
            transparent
          );
        }

        .genre-marquee-track {
          display: flex;
          flex-wrap: nowrap;
          width: max-content;
          animation: genre-marquee-scroll 32s linear infinite;
        }

        .genre-marquee-group {
          display: flex;
          flex-wrap: nowrap;
          align-items: center;
          white-space: nowrap;
          flex-shrink: 0;
          gap: clamp(35px, 5vw, 85px);
          padding-right: clamp(35px, 5vw, 85px);
        }

        .genre-marquee-word {
          font-family: var(--nvm-display);
          font-size: clamp(34px, 5.5vw, 78px);
          font-weight: 800;
          letter-spacing: -0.035em;
          line-height: 1.2;
          color: transparent;
          -webkit-text-stroke: 1.5px #ab91e8;
          cursor: default;
          transition: color 0.25s ease, filter 0.25s ease;
        }

        .genre-marquee-word:hover {
          color: #c4a5ff;
          -webkit-text-stroke: 1.5px #c4a5ff;
          filter: drop-shadow(
            0 0 12px rgba(196, 165, 255, 0.4)
          );
        }

        .genre-marquee:hover .genre-marquee-track {
          animation-play-state: paused;
        }

        @keyframes genre-marquee-scroll {
          from {
            transform: translateX(0);
          }
          to {
            transform: translateX(-50%);
          }
        }

        @media (max-width: 600px) {
          .genre-marquee {
            padding: 18px 0;
          }

          .genre-marquee-word {
            font-size: 34px;
          }
        }

        @media (prefers-reduced-motion: reduce) {
          .genre-marquee-track {
            animation: none;
          }
        }
      `}</style>
    </section>
  );
}