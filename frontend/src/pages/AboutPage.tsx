import React from "react";
import { Link } from "react-router-dom";
import {
  Activity,
  CheckCircle2,
  Cpu,
  Database,
  Network,
  Sparkles,
} from "lucide-react";

import { CosmicParticleOrb } from "../components/CosmicParticleOrb";
import { ErrorState } from "../components/StateFeedback";
import { useMovieApi } from "../context/ApiModeContext";
import type { HealthResponse } from "../types/movie";


export function AboutPage() {
  const { baseUrl, api } = useMovieApi();

  const [health, setHealth] =
    React.useState<HealthResponse | null>(null);

  const [loading, setLoading] = React.useState(false);

  const [error, setError] =
    React.useState<string | null>(null);


  const checkHealth = React.useCallback(async () => {
    setLoading(true);
    setError(null);

    try {
      const res = await api.getHealth();
      setHealth(res);
    } catch (err) {
      setHealth(null);

      setError(
        err instanceof Error
          ? err.message
          : "Health check failed."
      );
    } finally {
      setLoading(false);
    }
  }, [api]);


  React.useEffect(() => {
    checkHealth();
  }, [checkHealth]);


  return (
    <div className="nvm-container nvm-section nvm-fade-up">

      {/* About Hero Section */}

      <div
        style={{
          display: "grid",
          gridTemplateColumns:
            "repeat(auto-fit, minmax(300px, 1fr))",
          gap: 32,
          alignItems: "center",
          marginBottom: 42,
        }}
      >
        <div>
          <span
            className="nvm-kicker"
            style={{ marginBottom: 10 }}
          >
            <span className="nvm-kicker-dot" />
            About Never Watch Movie
          </span>

          <h1
            className="nvm-h1"
            style={{
              fontSize: "clamp(32px, 4.2vw, 56px)",
            }}
          >
            Cinematic Discovery as an Explainable Universe.
          </h1>

          <p className="nvm-lede" style={{ marginTop: 14 }}>
            Never Watch Movie pairs a FastAPI
            machine-learning backend with a Cytoscape.js
            interactive network explorer. Recommendation
            scores and graph connections include
            explanations of their underlying features
            and contributions.
          </p>

          <div
            style={{
              display: "flex",
              flexWrap: "wrap",
              gap: 12,
              marginTop: 18,
            }}
          >
            <Link
              to="/find-movie"
              className="nvm-btn nvm-btn-primary"
            >
              <Sparkles size={14} />
              Launch Questionnaire
            </Link>

            <Link
              to="/universe/557"
              className="nvm-btn nvm-btn-outline"
            >
              <Network size={14} />
              Open Movie Universe
            </Link>
          </div>
        </div>

        <div
          style={{
            display: "flex",
            justifyContent: "center",
          }}
        >
          <CosmicParticleOrb size={300} seed={862} />
        </div>
      </div>


      {/* Architecture Cards */}

      <div
        style={{
          display: "grid",
          gridTemplateColumns:
            "repeat(auto-fit, minmax(260px, 1fr))",
          gap: 18,
          marginBottom: 42,
        }}
      >

        {/* Backend ML Engine */}

        <article
          className="nvm-glass"
          style={{ padding: 22 }}
        >
          <Cpu
            size={22}
            style={{
              color: "var(--nvm-cyan)",
              marginBottom: 10,
            }}
          />

          <h2 className="nvm-h3">
            Backend ML Engine
          </h2>

          <p
            style={{
              color: "var(--nvm-soft)",
              fontSize: 14,
              marginTop: 8,
            }}
          >
            Powered by sentence-transformer plot
            embeddings (384-dimensional), TF-IDF keyword
            scoring, genre Jaccard similarity,
            director and cast overlap, and regional
            eligibility filtering.
          </p>
        </article>


        {/* Movie Universe Graph */}

        <article
          className="nvm-glass"
          style={{ padding: 22 }}
        >
          <Network
            size={22}
            style={{
              color: "var(--nvm-magenta)",
              marginBottom: 10,
            }}
          />

          <h2 className="nvm-h3">
            Interactive Movie Universe
          </h2>

          <p
            style={{
              color: "var(--nvm-soft)",
              fontSize: 14,
              marginTop: 8,
            }}
          >
            Explore multi-level movie connections using
            Cytoscape.js, incremental node expansion,
            similarity relationships and explainable
            graph edges, with up to 100 visible nodes.
          </p>
        </article>


        {/* Live API Integration */}

        <article
          className="nvm-glass"
          style={{ padding: 22 }}
        >
          <Database
            size={22}
            style={{
              color: "var(--nvm-accent-bright)",
              marginBottom: 10,
            }}
          />

          <h2 className="nvm-h3">
            Live API Integration
          </h2>

          <p
            style={{
              color: "var(--nvm-soft)",
              fontSize: 14,
              marginTop: 8,
            }}
          >
            Movie search, recommendations, metadata,
            questionnaire results and interactive graph
            connections are retrieved directly from
            the FastAPI backend.
          </p>
        </article>
      </div>


      {/* Backend Health Inspector */}

      <section
        className="nvm-glass"
        id="api"
        style={{ padding: 26 }}
      >
        <div
          style={{
            display: "flex",
            flexWrap: "wrap",
            alignItems: "center",
            justifyContent: "space-between",
            gap: 14,
            marginBottom: 18,
          }}
        >
          <div>
            <span
              className="nvm-mono"
              style={{ color: "var(--nvm-cyan)" }}
            >
              System Status
            </span>

            <h2
              className="nvm-h3"
              style={{ marginTop: 4 }}
            >
              Backend Health Inspector
            </h2>
          </div>

          <button
            type="button"
            className="nvm-btn nvm-btn-primary"
            onClick={checkHealth}
            disabled={loading}
          >
            <Activity size={14} />

            {loading
              ? "Checking..."
              : "Check Health"}
          </button>
        </div>


        {/* Configured Backend Endpoint */}

        <div
          className="nvm-mono"
          style={{
            color: "var(--nvm-muted)",
            marginBottom: 18,
            overflowWrap: "anywhere",
          }}
        >
          API Endpoint: {baseUrl}
        </div>


        {/* Loading State */}

        {loading && (
          <p className="nvm-mono">
            Checking backend connection...
          </p>
        )}


        {/* Error State */}

        {!loading && error && (
          <ErrorState
            title="Backend Unreachable"
            message={error}
            onRetry={checkHealth}
          />
        )}


        {/* Health Statistics */}

        {!loading && health && (
          <div
            style={{
              display: "grid",
              gridTemplateColumns:
                "repeat(auto-fit, minmax(170px, 1fr))",
              gap: 12,
              padding: 16,
              borderRadius: 16,
              background: "rgba(255,255,255,0.04)",
              border:
                "1px solid rgba(34,197,94,0.3)",
            }}
          >

            {/* Backend Status */}

            <div>
              <span
                className="nvm-mono"
                style={{
                  color: "#4ade80",
                  display: "flex",
                  alignItems: "center",
                  gap: 5,
                }}
              >
                <CheckCircle2 size={12} />
                Status
              </span>

              <strong style={{ fontSize: 14 }}>
                {health.status}
              </strong>
            </div>


            {/* Catalog Size */}

            <div>
              <span
                className="nvm-mono"
                style={{ color: "var(--nvm-muted)" }}
              >
                Catalog Size
              </span>

              <div style={{ fontWeight: 700 }}>
                {health.catalog_size.toLocaleString()}
              </div>
            </div>


            {/* Indexed Movies */}

            <div>
              <span
                className="nvm-mono"
                style={{ color: "var(--nvm-muted)" }}
              >
                Indexed Movies
              </span>

              <div style={{ fontWeight: 700 }}>
                {health.indexed_movies.toLocaleString()}
              </div>
            </div>


            {/* Embedding Dimensions */}

            <div>
              <span
                className="nvm-mono"
                style={{ color: "var(--nvm-muted)" }}
              >
                Embedding Shape
              </span>

              <div style={{ fontWeight: 700 }}>
                {health.embedding_shape.join(" × ")}
              </div>
            </div>


            {/* Graph Candidates */}

            <div>
              <span
                className="nvm-mono"
                style={{ color: "var(--nvm-muted)" }}
              >
                Graph Candidates
              </span>

              <div style={{ fontWeight: 700 }}>
                {health.graph_candidates.toLocaleString()}
              </div>
            </div>
          </div>
        )}
      </section>
    </div>
  );
}