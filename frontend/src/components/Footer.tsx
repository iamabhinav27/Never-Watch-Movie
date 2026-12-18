import { Link } from "react-router-dom";
import { useMovieApi } from "../context/ApiModeContext";
import { BubbleField } from "./BubbleField";
import { CosmicLogo } from "./CosmicLogo";

export function Footer() {
  const { mode, baseUrl } = useMovieApi();

  return (
    <footer style={{ marginTop: "auto" }}>
      <div className="nvm-foot-band">
        <BubbleField seed={4040} density={1.9} scale={0.55} interactive={true} />
        <div className="nvm-container nvm-foot-band-title">
          <div>
            <span className="nvm-mono" style={{ color: "rgba(255,255,255,0.78)", fontSize: 10 }}>
              Stage 7 · Cosmic Cinema Discovery
            </span>
            <div
              className="nvm-display"
              style={{ fontSize: "clamp(22px, 3.4vw, 42px)", color: "#ffffff", marginTop: 4 }}
            >
              ONE MOVIE. ENDLESS CONNECTIONS.
            </div>
          </div>
          <CosmicLogo size={52} follow={false} />
        </div>
      </div>

      <div
        className="nvm-container"
        style={{
          paddingTop: 26,
          paddingBottom: 28,
          display: "flex",
          flexWrap: "wrap",
          alignItems: "center",
          justifyContent: "space-between",
          gap: 16,
          borderTop: "1px solid var(--nvm-line)",
        }}
      >
        <div style={{ display: "flex", flexDirection: "column", gap: 4 }}>
          <strong style={{ fontFamily: "var(--nvm-display)", fontSize: 14 }}>
            Never Watch Movie
          </strong>
          <span className="nvm-mono" style={{ fontSize: 10.5, color: "var(--nvm-muted)" }}>
            Mode: {mode.toUpperCase()} · Endpoint: {baseUrl}
          </span>
        </div>

        <nav style={{ display: "flex", flexWrap: "wrap", gap: 18 }} aria-label="Footer links">
          <Link to="/explore" className="nvm-mono" style={{ color: "var(--nvm-soft)" }}>
            Explore
          </Link>
          <Link to="/find-movie" className="nvm-mono" style={{ color: "var(--nvm-soft)" }}>
            Find My Movie
          </Link>
          <Link to="/universe" className="nvm-mono" style={{ color: "var(--nvm-soft)" }}>
            Movie Universe
          </Link>
          <Link to="/about" className="nvm-mono" style={{ color: "var(--nvm-soft)" }}>
            About Project
          </Link>
        </nav>

        <span className="nvm-mono" style={{ color: "var(--nvm-muted)" }}>
          © {new Date().getFullYear()} Never Watch Movie
        </span>
      </div>
    </footer>
  );
}
