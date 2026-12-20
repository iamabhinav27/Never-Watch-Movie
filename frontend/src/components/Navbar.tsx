import React from "react";
import { Link, NavLink } from "react-router-dom";
import { BotMessageSquare, Menu, Network, Sparkles, X } from "lucide-react";
import { CosmicLogo } from "./CosmicLogo";
import "./NavbarNebula.css";

const NAV_ITEMS = [
  { label: "Home", to: "/" },
  { label: "Explore", to: "/explore" },
  { label: "Find My Movie", to: "/find-movie" },
  { label: "Movie Universe", to: "/universe" },
  { label: "About", to: "/about" },
];

export function Navbar() {
  const [menuOpen, setMenuOpen] = React.useState(false);

  return (
    <header className="nvm-nav">
      <div className="nvm-container nvm-nav-inner">
        <Link
          to="/"
          className="nvm-brand"
          onClick={() => setMenuOpen(false)}
        >
          <CosmicLogo size={34} />
          <span>NEVER WATCH MOVIE</span>
        </Link>

        <nav
          className="nvm-nav-links"
          aria-label="Main navigation"
        >
          {NAV_ITEMS.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.to === "/"}
              className="nvm-nav-link"
            >
              {item.label}
            </NavLink>
          ))}
        </nav>

        <div className="nvm-nav-actions">
          <NavLink
            to="/chat"
            className="nvm-nebula-action"
            aria-label="Nebula AI"
            title="Nebula AI"
            onClick={() => setMenuOpen(false)}
          >
            <span className="nvm-nebula-action-icon" aria-hidden="true">
              <BotMessageSquare size={18} strokeWidth={1.9} />
            </span>
            <span className="nvm-nebula-action-label">Nebula AI</span>
          </NavLink>

          <Link
            to="/find-movie"
            className="nvm-btn nvm-btn-primary nvm-nav-cta"
            style={{
              padding: "10px 15px",
              fontSize: 11.5,
            }}
          >
            <Sparkles size={13} aria-hidden="true" />
            Find Movie
          </Link>

          <button
            type="button"
            className="nvm-burger"
            aria-label={
              menuOpen
                ? "Close navigation menu"
                : "Open navigation menu"
            }
            aria-expanded={menuOpen}
            onClick={() => setMenuOpen((v) => !v)}
          >
            {menuOpen ? <X size={18} /> : <Menu size={18} />}
          </button>
        </div>
      </div>

      {menuOpen && (
        <nav
          className="nvm-mobile-nav"
          aria-label="Mobile navigation"
        >
          {NAV_ITEMS.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.to === "/"}
              className="nvm-nav-link"
              onClick={() => setMenuOpen(false)}
            >
              {item.label}
            </NavLink>
          ))}

          <NavLink
            to="/chat"
            className="nvm-nav-link nvm-mobile-nebula-link"
            onClick={() => setMenuOpen(false)}
          >
            <BotMessageSquare size={17} aria-hidden="true" /> Nebula AI
          </NavLink>

          <div
            style={{
              display: "flex",
              gap: 10,
              paddingTop: 10,
            }}
          >
            <Link
              to="/find-movie"
              className="nvm-btn nvm-btn-primary"
              style={{ flex: 1 }}
              onClick={() => setMenuOpen(false)}
            >
              <Sparkles size={14} />
              Find My Movie
            </Link>

            <Link
              to="/universe"
              className="nvm-btn nvm-btn-outline"
              style={{ flex: 1 }}
              onClick={() => setMenuOpen(false)}
            >
              <Network size={14} />
              Universe
            </Link>
          </div>
        </nav>
      )}
    </header>
  );
}