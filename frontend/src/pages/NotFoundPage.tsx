import { Link } from "react-router-dom";
import { Compass, Home } from "lucide-react";
import { CosmicParticleOrb } from "../components/CosmicParticleOrb";

export function NotFoundPage() {
  return (
    <div
      className="nvm-container nvm-section"
      style={{
        display: "flex",
        flexDirection: "column",
        alignItems: "center",
        textAlign: "center",
        gap: 16,
      }}
    >
      <CosmicParticleOrb size={220} seed={404} />
      <span className="nvm-kicker">
        <span className="nvm-kicker-dot" />
        404 · Uncharted Sector
      </span>
      <h1 className="nvm-h2">This Movie Coordinate Does Not Exist</h1>
      <p className="nvm-lede" style={{ margin: 0 }}>
        The page or film route you requested is outside the mapped Nebula catalog.
      </p>
      <div style={{ display: "flex", gap: 12, flexWrap: "wrap", justifyContent: "center", marginTop: 8 }}>
        <Link to="/" className="nvm-btn nvm-btn-primary">
          <Home size={14} /> Return Home
        </Link>
        <Link to="/universe/557" className="nvm-btn nvm-btn-outline">
          <Compass size={14} /> Explore Movie Universe
        </Link>
      </div>
    </div>
  );
}
