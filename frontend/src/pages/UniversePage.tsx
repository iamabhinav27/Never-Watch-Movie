import React from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import cytoscape, { type Core, type EdgeSingular, type NodeSingular } from "cytoscape";
import {
  Compass,
  Expand,
  ExternalLink,
  Loader2,
  Maximize2,
  Minimize2,
  Network,
  PlusCircle,
  RotateCcw,
  Sparkles,
  ZoomIn,
  ZoomOut,
} from "lucide-react";
import { StarfieldBackground } from "../components/CosmicBackground";
import { ExplanationPanel } from "../components/ExplanationPanel";
import { GlassSearchBar } from "../components/GlassSearchBar";
import { MoviePosterFallback } from "../components/MovieCard";
import { ErrorState } from "../components/StateFeedback";
import { useMovieApi } from "../context/ApiModeContext";
import { GENRE_COLORS } from "../mocks/fixtures";
import type {
  EdgeExplanation,
  GraphNodePayload,
  InitialGraphResponse,
  Movie,
} from "../types/movie";
import {
  computeGraphMerge,
  MAX_GRAPH_NODES,
  stableEdgeId,
} from "../utils/graphHelpers";
import { formatRating, formatRuntime, resolvePosterUrl } from "../utils/movieFormat";

const QUICK_SEEDS = [
  { id: 557, title: "Spider-Man" },
  { id: 12, title: "Finding Nemo" },
  { id: 862, title: "Toy Story" },
  { id: 11, title: "Star Wars" },
];

type SelectionState =
  | { kind: "node"; nodeId: number }
  | {
      kind: "edge";
      edgeId: string;
      sourceId: number;
      targetId: number;
      score: number;
      explanation: EdgeExplanation | null;
    }
  | null;

export function UniversePage() {
  const { seedId: paramSeed } = useParams<{ seedId?: string }>();
  const navigate = useNavigate();
  const { api } = useMovieApi();

  const seedId = React.useMemo(() => {
    const parsed = Number(paramSeed);
    return Number.isFinite(parsed) && parsed > 0 ? parsed : 557;
  }, [paramSeed]);

  const containerRef = React.useRef<HTMLDivElement | null>(null);
  const stageRef = React.useRef<HTMLDivElement | null>(null);
  const cyRef = React.useRef<Core | null>(null);

  const initialSnapshotRef = React.useRef<InitialGraphResponse | null>(null);
  const nodeMetaRef = React.useRef<Map<number, GraphNodePayload>>(new Map());
  const edgeExplanationRef = React.useRef<Map<string, EdgeExplanation>>(new Map());
  const movieDetailsCacheRef = React.useRef<Map<number, Movie>>(new Map());
  const graphRevisionRef = React.useRef(0);
  const expansionBusyRef = React.useRef(false);
  const seedIdRef = React.useRef(seedId);
  seedIdRef.current = seedId;

  const [loading, setLoading] = React.useState(true);
  const [expanding, setExpanding] = React.useState(false);
  const [explainLoading, setExplainLoading] = React.useState(false);
  const [error, setError] = React.useState<string | null>(null);
  const [statusNote, setStatusNote] = React.useState(
    "Click a movie for details, double-click a branch movie to expand, or click any edge to explain."
  );
  const [nodeCount, setNodeCount] = React.useState(0);
  const [edgeCount, setEdgeCount] = React.useState(0);
  const [selection, setSelection] = React.useState<SelectionState>(null);
  const [selectedMovie, setSelectedMovie] = React.useState<Movie | null>(null);
  const [selectedMovieLoading, setSelectedMovieLoading] = React.useState(false);
  const [failedPosterUrl, setFailedPosterUrl] = React.useState<string | null>(null);
  const [isFullscreen, setIsFullscreen] = React.useState(false);
  const [expandedNodes, setExpandedNodes] = React.useState<Set<number>>(new Set());

  // Ref for handler so Cytoscape event bindings always call latest logic
  const expandHandlerRef = React.useRef<(targetId: number) => void>(() => {});

  const fetchMovieDetailsLazy = React.useCallback(
    async (ids: number[]) => {
      const missing = ids.filter((id) => !movieDetailsCacheRef.current.has(id));
      if (!missing.length) return;

      const batchSize = 4;
      for (let i = 0; i < missing.length; i += batchSize) {
        const batch = missing.slice(i, i + batchSize);
        await Promise.all(
          batch.map(async (id) => {
            try {
              const movie = await api.getMovieDetails(id);
              movieDetailsCacheRef.current.set(id, movie);
              const cy = cyRef.current;
              const poster = resolvePosterUrl(movie.poster_url);
              if (cy && poster) {
                const node = cy.getElementById(String(id));
                if (node && node.length > 0) {
                  node.data("posterUrl", poster);
                  node.data("hasPoster", 1);
                }
              }
            } catch {
              // Keep graceful genre-colored circular fallback node
            }
          })
        );
      }
    },
    [api]
  );

  const selectNode = React.useCallback(
    async (nodeId: number) => {
      setSelection({ kind: "node", nodeId });
      const cached = movieDetailsCacheRef.current.get(nodeId);
      if (cached) {
        setSelectedMovie(cached);
        setSelectedMovieLoading(false);
        return;
      }
      setSelectedMovie(null);
      setSelectedMovieLoading(true);
      try {
        const movie = await api.getMovieDetails(nodeId);
        movieDetailsCacheRef.current.set(nodeId, movie);
        setSelectedMovie(movie);
        const cy = cyRef.current;
        const poster = resolvePosterUrl(movie.poster_url);
        if (cy && poster) {
          const el = cy.getElementById(String(nodeId));
          if (el.length > 0) {
            el.data("posterUrl", poster);
            el.data("hasPoster", 1);
          }
        }
      } catch {
        setSelectedMovie(null);
      } finally {
        setSelectedMovieLoading(false);
      }
    },
    [api]
  );

  const selectEdge = React.useCallback(
    async (edgeEl: EdgeSingular) => {
      const edgeId = edgeEl.id();
      const sourceId = Number(edgeEl.data("source"));
      const targetId = Number(edgeEl.data("target"));
      const score = Number(edgeEl.data("score") ?? 0);

      const cached = edgeExplanationRef.current.get(edgeId) ?? null;
      setSelection({
        kind: "edge",
        edgeId,
        sourceId,
        targetId,
        score,
        explanation: cached,
      });

      if (cached) {
        setExplainLoading(false);
        return;
      }

      setExplainLoading(true);
      try {
        const fetched = await api.explainEdge(sourceId, targetId);
        const explanation: EdgeExplanation = {
          score: fetched.score,
          components: fetched.components,
        };
        edgeExplanationRef.current.set(edgeId, explanation);
        setSelection({
          kind: "edge",
          edgeId,
          sourceId,
          targetId,
          score: fetched.score,
          explanation,
        });
      } catch {
        setStatusNote("Unable to fetch detailed edge explanation from API.");
      } finally {
        setExplainLoading(false);
      }
    },
    [api]
  );

  const applyInitialGraph = React.useCallback(
    (snapshot: InitialGraphResponse) => {
      const cy = cyRef.current;
      if (!cy) return;

      graphRevisionRef.current += 1;
      nodeMetaRef.current.clear();
      edgeExplanationRef.current.clear();
      setExpandedNodes(new Set());

      cy.batch(() => {
        cy.elements().remove();

        const nodeElements = snapshot.nodes.map((n, idx) => {
          nodeMetaRef.current.set(n.id, n);
          const cached = movieDetailsCacheRef.current.get(n.id);
          const poster = cached ? resolvePosterUrl(cached.poster_url) : null;
          const depth = n.depth ?? (n.id === snapshot.seed_id ? 0 : 1);
          const angle = (idx / Math.max(1, snapshot.nodes.length)) * Math.PI * 2;
          const radius = depth === 0 ? 0 : depth * 170;

          return {
            group: "nodes" as const,
            data: {
              id: String(n.id),
              movieId: n.id,
              label: n.label,
              genre: n.genre,
              color: n.color,
              depth,
              isSeed: n.id === snapshot.seed_id ? 1 : 0,
              posterUrl: poster ?? "",
              hasPoster: poster ? 1 : 0,
            },
            position: {
              x: Math.cos(angle) * radius,
              y: Math.sin(angle) * radius,
            },
          };
        });

        const seenEdges = new Set<string>();
        const edgeElements: Array<{
          group: "edges";
          data: {
            id: string;
            source: string;
            target: string;
            score: number;
            label: string;
          };
        }> = [];

        for (const e of snapshot.edges) {
          if (e.from === e.to) continue;
          const eid = stableEdgeId(e.from, e.to);
          if (seenEdges.has(eid)) continue;
          seenEdges.add(eid);
          if (e.explanation) {
            edgeExplanationRef.current.set(eid, e.explanation);
          }
          edgeElements.push({
            group: "edges",
            data: {
              id: eid,
              source: String(e.from),
              target: String(e.to),
              score: e.score,
              label: `${Math.round(e.score * 100)}%`,
            },
          });
        }

        cy.add([...nodeElements, ...edgeElements]);
      });

      setNodeCount(cy.nodes().length);
      setEdgeCount(cy.edges().length);

      // Lay out the graph before fitting, so the initial view uses the
      // available canvas rather than a narrow portrait-shaped cluster.
      cy.layout({
        name: "cose",
        animate: false,
        fit: false,
        randomize: false,
        nodeDimensionsIncludeLabels: true,
        nodeRepulsion: () => 10000,
        idealEdgeLength: () => 120,
        edgeElasticity: () => 100,
        gravity: 0.45,
        componentSpacing: 60,
      }).run();

      const box = cy.nodes().boundingBox({ includeLabels: false });
      if (cy.width() > cy.height() * 1.2 && box.h > box.w * 1.15) {
        const cx = (box.x1 + box.x2) / 2;
        const cyCenter = (box.y1 + box.y2) / 2;

        cy.nodes().positions((node) => {
          const p = node.position();
          return {
            x: cx + (p.y - cyCenter),
            y: cyCenter - (p.x - cx),
          };
        });
      }

      cy.fit(undefined, 16);

      selectNode(snapshot.seed_id);
      fetchMovieDetailsLazy(snapshot.nodes.map((n) => n.id));
    },
    [fetchMovieDetailsLazy, selectNode]
  );

  const handleExpandNode = React.useCallback(
    async (targetId: number) => {
      const cy = cyRef.current;
      if (!cy || expanding || expansionBusyRef.current || loading) return;

      if (targetId === seedIdRef.current) {
        setStatusNote(
          "Seed movie is anchored at the center. Select or double-click a connected movie to expand deeper."
        );
        return;
      }

      const visibleIds = cy.nodes().map((n) => Number(n.id()));
      if (visibleIds.length >= MAX_GRAPH_NODES) {
        setStatusNote(
          `Maximum ${MAX_GRAPH_NODES} visible movies reached. Start a fresh graph from any movie to explore further.`
        );
        return;
      }

      expansionBusyRef.current = true;
      const revision = graphRevisionRef.current;
      const requestSeed = seedIdRef.current;
      setExpanding(true);
      setStatusNote(`Expanding connections around ${nodeMetaRef.current.get(targetId)?.label ?? `#${targetId}`}...`);

      try {
        const res = await api.expandGraph(targetId, requestSeed, visibleIds);
        if (cyRef.current !== cy || graphRevisionRef.current !== revision ||
            seedIdRef.current !== requestSeed) return;

        const existingNodes = new Set(visibleIds);
        const existingEdges = new Set(cy.edges().map((e) => e.id()));
        const merge = computeGraphMerge(
          existingNodes,
          existingEdges,
          res.nodes,
          res.edges,
          MAX_GRAPH_NODES
        );

        setExpandedNodes((prev) => new Set(prev).add(targetId));

        if (merge.addedNodes.length === 0 && merge.addedEdges.length === 0) {
          setStatusNote(
            `No additional connections available for ${nodeMetaRef.current.get(targetId)?.label ?? "this movie"}.`
          );
          return;
        }

        const anchor = cy.getElementById(String(targetId));
        const anchorPos = anchor.length ? anchor.position() : { x: 0, y: 0 };

        // Place additions in nearby free space without moving the existing network.
        const occupied = cy.nodes().map((node) => ({ ...node.position() }));
        const seed = cy.getElementById(String(requestSeed));
        const seedPosition = seed.length ? seed.position() : { x: 0, y: 0 };
        const outwardAngle = Math.atan2(anchorPos.y - seedPosition.y, anchorPos.x - seedPosition.x);
        const placeNode = () => {
          for (let ring = 1; ; ring += 1) {
            const radius = ring * 185;
            const slots = Math.max(12, Math.ceil(2 * Math.PI * radius / 175));
            for (let step = 0; step < slots; step += 1) {
              const offset = step === 0 ? 0 : Math.ceil(step / 2) * (step % 2 ? 1 : -1);
              const angle = outwardAngle + offset * 2 * Math.PI / slots;
              const position = {
                x: anchorPos.x + Math.cos(angle) * radius,
                y: anchorPos.y + Math.sin(angle) * radius,
              };
              const clear = occupied.every((other) =>
                Math.hypot(other.x - position.x, other.y - position.y) >= 180
              );
              if (clear) {
                occupied.push(position);
                return position;
              }
            }
          }
        };

        cy.batch(() => {
          const newNodes = merge.addedNodes.map((n) => {
            nodeMetaRef.current.set(n.id, n);
            const cached = movieDetailsCacheRef.current.get(n.id);
            const poster = cached ? resolvePosterUrl(cached.poster_url) : null;
            return {
              group: "nodes" as const,
              data: {
                id: String(n.id),
                movieId: n.id,
                label: n.label,
                genre: n.genre,
                color: n.color,
                depth: 3,
                isSeed: 0,
                posterUrl: poster ?? "",
                hasPoster: poster ? 1 : 0,
              },
              position: placeNode(),
            };
          });

          const newEdges = merge.addedEdges.map((e) => {
            const eid = stableEdgeId(e.from, e.to);
            if (e.explanation) {
              edgeExplanationRef.current.set(eid, e.explanation);
            }
            return {
              group: "edges" as const,
              data: {
                id: eid,
                source: String(e.from),
                target: String(e.to),
                score: e.score,
                label: `${Math.round(e.score * 100)}%`,
              },
            };
          });

          cy.add([...newNodes, ...newEdges]);
        });

        // Frame small expanded graphs; leave larger graphs at their current zoom.
        if (cy.nodes().length <= 24) cy.fit(undefined, 16);

        setNodeCount(cy.nodes().length);
        setEdgeCount(cy.edges().length);
        setStatusNote(
          `Expanded ${nodeMetaRef.current.get(targetId)?.label ?? "movie"}: added ${merge.addedNodes.length} ${merge.addedNodes.length === 1 ? "movie" : "movies"} (${cy.nodes().length}/${MAX_GRAPH_NODES}).`
        );

        fetchMovieDetailsLazy(merge.addedNodes.map((n) => n.id));
      } catch (err) {
        setStatusNote(
          err instanceof Error ? err.message : "Failed to expand movie connections."
        );
      } finally {
        expansionBusyRef.current = false;
        setExpanding(false);
      }
    },
    [api, expanding, loading, fetchMovieDetailsLazy]
  );

  expandHandlerRef.current = handleExpandNode;

  // Initialize Cytoscape instance once
  React.useEffect(() => {
    const container = containerRef.current;
    if (!container) return;

    const cy = cytoscape({
      container,
      minZoom: 0.25,
      maxZoom: 2.6,
      wheelSensitivity: 0.22,
      style: [
        {
          selector: "node",
          style: {
            "background-color": "data(color)",
            "border-color": "data(color)",
            "border-width": 3.5,
            width: 100,
            height: 100,
            label: "data(label)",
            color: "#f2f4ff",
            "font-size": 20,
            "font-family": "Inter, system-ui, sans-serif",
            "font-weight": 600,
            "text-valign": "bottom",
            "text-halign": "center",
            "text-margin-y": 12,
            "text-wrap": "ellipsis",
            "text-max-width": "200px",
            "text-background-color": "#060718",
            "text-background-opacity": 0.78,
            "text-background-padding": "3px",
            "text-background-shape": "roundrectangle",
            "transition-property": "opacity, border-width, width, height",
            "transition-duration": 180,
          },
        },
        {
  selector: "node[hasPoster = 1]",
  style: {
    "background-image": "data(posterUrl)",
    "background-image-crossorigin": "null" as unknown as "anonymous",
    "background-fit": "cover",
    "background-clip": "node",
  },
},
        {
          selector: "node[isSeed = 1]",
          style: {
            width: 130,
            height: 130,
            "border-width": 5,
            "border-color": "#7cd3ff",
            "font-size": 23,
            "font-weight": 700,
            "z-index": 20,
          },
        },
        {
          selector: "node:selected",
          style: {
            "border-color": "#ff4fd2",
            "border-width": 5,
          },
        },
        {
          selector: "node.highlighted",
          style: {
            "text-wrap": "wrap",
            "text-max-width": "200px",
            "z-index": 21,
          },
        },
        {
          selector: "edge",
          style: {
            width: "mapData(score, 0.15, 1.0, 2.5, 6.5)",
            "line-color": "#8e83ba",
            "curve-style": "bezier",
            opacity: 0.85,
            "transition-property": "line-color, opacity, width",
            "transition-duration": 180,
          },
        },
        {
          selector: "edge:selected, edge.highlighted",
          style: {
            label: "data(label)",
            color: "#f2f4ff",
            "font-size": 17,
            "font-weight": 700,
            "text-background-color": "#060718",
            "text-background-opacity": 0.92,
            "text-background-padding": "4px",
            "line-color": "#ff4fd2",
            opacity: 1,
            width: 5.5,
            "z-index": 15,
          },
        },
        {
          selector: ".dimmed",
          style: {
            opacity: 0.2,
          },
        },
        {
          selector: ".highlighted",
          style: {
            opacity: 1,
            "line-color": "#7cd3ff",
          },
        },
      ],
    });

    cyRef.current = cy;

    let lastTapNode: { id: string; time: number } | null = null;

    cy.on("tap", "node", (evt) => {
      const node = evt.target as NodeSingular;
      const now = Date.now();
      const idNum = Number(node.id());
      selectNode(idNum);

      // Detect double-click / double-tap reliably across mouse & touch
      if (lastTapNode && lastTapNode.id === node.id() && now - lastTapNode.time < 340) {
        lastTapNode = null;
        expandHandlerRef.current(idNum);
      } else {
        lastTapNode = { id: node.id(), time: now };
      }
    });

    cy.on("tap", "edge", (evt) => {
      const edge = evt.target as EdgeSingular;
      selectEdge(edge);
    });

    cy.on("mouseover", "node", (evt) => {
      const node = evt.target as NodeSingular;
      const hood = node.closedNeighborhood();
      cy.elements().difference(hood).addClass("dimmed");
      hood.addClass("highlighted");
    });

    cy.on("mouseout", "node", () => {
      cy.elements().removeClass("dimmed highlighted");
    });

    cy.on("mouseover", "edge", (evt) => {
      const edge = evt.target as EdgeSingular;
      const hood = edge.connectedNodes().union(edge);
      cy.elements().difference(hood).addClass("dimmed");
      hood.addClass("highlighted");
    });

    cy.on("mouseout", "edge", () => {
      cy.elements().removeClass("dimmed highlighted");
    });

    const observer = typeof ResizeObserver === "undefined" ? null :
      new ResizeObserver(() => { if (!cy.destroyed()) cy.resize(); });
    observer?.observe(container);
    return () => {
      observer?.disconnect();
      cy.destroy();
      cyRef.current = null;
    };
  }, [selectEdge, selectNode]);

  // Load initial graph whenever seedId or API service changes
  const loadGraph = React.useCallback(async () => {
    setLoading(true);
    const revision = ++graphRevisionRef.current;
    initialSnapshotRef.current = null;
    setError(null);
    setStatusNote("Loading cosmic movie neighborhood...");
    try {
      const snapshot = await api.getInitialGraph(seedId);
      if (graphRevisionRef.current !== revision || seedIdRef.current !== seedId) return;
      initialSnapshotRef.current = snapshot;
      setLoading(false);
      applyInitialGraph(snapshot);
      setStatusNote(
        `Loaded ${snapshot.nodes.length} movies & ${snapshot.edges.length} connections around ${nodeMetaRef.current.get(seedId)?.label ?? `#${seedId}`}.`
      );
    } catch (err) {
      if (graphRevisionRef.current === revision) {
        setError(err instanceof Error ? err.message : "Failed to load Movie Universe graph.");
        setLoading(false);
      }
      return;
    }

  }, [api, seedId, applyInitialGraph]);

  React.useEffect(() => {
    loadGraph();
  }, [loadGraph]);

  // Fullscreen listener
  React.useEffect(() => {
    const onFs = () => setIsFullscreen(Boolean(document.fullscreenElement));
    document.addEventListener("fullscreenchange", onFs);
    return () => document.removeEventListener("fullscreenchange", onFs);
  }, []);

  const toggleFullscreen = async () => {
    const el = stageRef.current;
    if (!el) return;
    try {
      if (!document.fullscreenElement) {
        await el.requestFullscreen();
      } else {
        await document.exitFullscreen();
      }
    } catch {
      // ignore unsupported fullscreen in headless browsers
    }
  };

  const resetGraph = () => {
    if (initialSnapshotRef.current) {
      applyInitialGraph(initialSnapshotRef.current);
      setStatusNote("Graph reset to initial multi-level neighborhood.");
    }
  };

  const fitGraph = () => {
    cyRef.current?.fit(undefined, 16);
  };

  const zoomBy = (factor: number) => {
    const cy = cyRef.current;
    if (!cy) return;
    cy.zoom({
      level: cy.zoom() * factor,
      renderedPosition: { x: cy.width() / 2, y: cy.height() / 2 },
    });
  };

  const selectedNodeMeta =
    selection?.kind === "node" ? nodeMetaRef.current.get(selection.nodeId) : null;
  const isSelectedSeed = selection?.kind === "node" && selection.nodeId === seedId;

  return (
    <div className="nvm-container nvm-section nvm-fade-up" style={{ paddingTop: 26 }}>
      {/* Top Seed Switcher & Header */}
      <div
        style={{
          display: "flex",
          flexWrap: "wrap",
          alignItems: "flex-end",
          justifyContent: "space-between",
          gap: 16,
          marginBottom: 18,
        }}
      >
        <div>
          <span className="nvm-kicker" style={{ marginBottom: 8 }}>
            <span className="nvm-kicker-dot" />
            Phase 2 · Interactive Network
          </span>
          <h1 className="nvm-h2">Movie Universe Explorer</h1>
        </div>

        <div style={{ width: "min(440px, 100%)" }}>
          <GlassSearchBar
            compact
            placeholder="Start a fresh graph from another movie..."
            onSelectMovie={(movie) => navigate(`/universe/${movie.movie_id}`)}
            onSubmitSearch={(q) => {
              api.searchMovies(q, 1).then((res) => {
                if (res.results[0]) navigate(`/universe/${res.results[0].movie_id}`);
              });
            }}
          />
        </div>
      </div>

      {/* Quick Seed Chips */}
      <div
        style={{
          display: "flex",
          flexWrap: "wrap",
          alignItems: "center",
          justifyContent: "space-between",
          gap: 12,
          marginBottom: 16,
        }}
      >
        <div style={{ display: "flex", flexWrap: "wrap", gap: 8, alignItems: "center" }}>
          <span className="nvm-mono" style={{ color: "var(--nvm-muted)", marginRight: 4 }}>
            Seeds:
          </span>
          {QUICK_SEEDS.map((s) => (
            <button
              key={s.id}
              type="button"
              className="nvm-chip"
              aria-pressed={seedId === s.id}
              style={{ padding: "6px 12px", fontSize: 11 }}
              onClick={() => navigate(`/universe/${s.id}`)}
            >
              {s.title}
            </button>
          ))}
        </div>

        <div className="nvm-mono" style={{ color: "var(--nvm-cyan)" }}>
          {nodeCount} / {MAX_GRAPH_NODES} movies · {edgeCount} connections
        </div>
      </div>

      {error && (
        <div style={{ marginBottom: 20 }}>
          <ErrorState title="Graph Load Error" message={error} onRetry={loadGraph} />
        </div>
      )}

      {/* Main Split Workspace: Cytoscape Stage + Inspector Panel */}
      <div
        ref={stageRef}
        className="nvm-universe-layout"
        style={{
          display: "grid",
          gridTemplateColumns: "minmax(0, 1fr) minmax(290px, 340px)",
          gap: 18,
          alignItems: "stretch",
          background: isFullscreen ? "var(--nvm-bg)" : undefined,
          padding: isFullscreen ? 16 : 0,
        }}
      >
        {/* Cytoscape Canvas Card */}
        <div
          className="nvm-glass nvm-universe-canvas-card"
          style={{
            position: "relative",
            height: isFullscreen ? "calc(100dvh - 32px)" : "clamp(650px, calc(100dvh - 160px), 1000px)",
            minHeight: 420,
            display: "flex",
            flexDirection: "column",
            overflow: "hidden",
          }}
        >
          {/* Floating Graph Controls Toolbar */}
          <div
            style={{
              display: "flex",
              flexWrap: "wrap",
              alignItems: "center",
              justifyContent: "space-between",
              gap: 10,
              padding: "12px 16px",
              borderBottom: "1px solid var(--nvm-line)",
              background: "rgba(6, 7, 24, 0.72)",
              zIndex: 5,
            }}
          >
            <div style={{ display: "flex", flexWrap: "wrap", gap: 6 }}>
              <button
                type="button"
                className="nvm-btn-ghost"
                aria-label="Zoom in"
                onClick={() => zoomBy(1.22)}
                style={{ padding: "7px 10px" }}
              >
                <ZoomIn size={15} />
              </button>
              <button
                type="button"
                className="nvm-btn-ghost"
                aria-label="Zoom out"
                onClick={() => zoomBy(0.82)}
                style={{ padding: "7px 10px" }}
              >
                <ZoomOut size={15} />
              </button>
              <button
                type="button"
                className="nvm-btn-ghost"
                aria-label="Fit graph to view"
                onClick={fitGraph}
                style={{ display: "inline-flex", alignItems: "center", gap: 5, fontSize: 12 }}
              >
                <Compass size={14} /> Fit
              </button>
              <button
                type="button"
                className="nvm-btn-ghost"
                aria-label="Reset graph"
                onClick={resetGraph}
                disabled={loading || expanding}
                style={{ display: "inline-flex", alignItems: "center", gap: 5, fontSize: 12 }}
              >
                <RotateCcw size={14} /> Reset
              </button>
              <button
                type="button"
                className="nvm-btn-ghost"
                aria-label={isFullscreen ? "Exit fullscreen" : "Enter fullscreen"}
                onClick={toggleFullscreen}
                style={{ padding: "7px 10px" }}
              >
                {isFullscreen ? <Minimize2 size={15} /> : <Maximize2 size={15} />}
              </button>
            </div>

            {selection?.kind === "node" && (
              <button
                type="button"
                className="nvm-btn nvm-btn-primary"
                disabled={expanding || isSelectedSeed || nodeCount >= MAX_GRAPH_NODES}
                onClick={() => handleExpandNode(selection.nodeId)}
                style={{ padding: "8px 14px", fontSize: 11.5 }}
              >
                {expanding ? (
                  <Loader2 size={13} style={{ animation: "nvm-spin 0.9s linear infinite" }} />
                ) : (
                  <PlusCircle size={13} />
                )}
                {isSelectedSeed
                  ? "Seed Anchored"
                  : expandedNodes.has(selection.nodeId)
                  ? "Expand More"
                  : "Expand Node"}
              </button>
            )}
          </div>

          {/* Cytoscape Mount */}
          <div
            className="nvm-cosmic-graph-mount"
            style={{
              position: "relative", flex: 1, minHeight: 0,
              background: "radial-gradient(circle at 50% 45%, rgba(111, 60, 255, 0.14), rgba(6, 7, 24, 0.95) 72%)",
            }}
          >
            <StarfieldBackground mode="graph" />
            <div
              ref={containerRef}
              aria-label="Interactive movie relationship network powered by Cytoscape.js"
              style={{
                width: "100%",
                height: "100%",
                minHeight: 0,
                position: "relative",
                background: "transparent",
              }}
            />
            {loading && (
              <div
                style={{
                  position: "absolute",
                  inset: 0,
                  display: "flex",
                  flexDirection: "column",
                  alignItems: "center",
                  justifyContent: "center",
                  gap: 12,
                  background: "rgba(6, 7, 24, 0.72)",
                  backdropFilter: "blur(6px)",
                  zIndex: 10,
                }}
              >
                <Loader2
                  size={28}
                  style={{ color: "var(--nvm-cyan)", animation: "nvm-spin 0.9s linear infinite" }}
                />
                <span className="nvm-mono">Building Movie Universe...</span>
              </div>
            )}
          </div>

          {/* Status & Genre Legend Bar */}
          <div
            style={{
              padding: "10px 16px",
              borderTop: "1px solid var(--nvm-line)",
              background: "rgba(6, 7, 24, 0.82)",
              display: "flex",
              flexWrap: "wrap",
              alignItems: "center",
              justifyContent: "space-between",
              gap: 10,
            }}
          >
            <span style={{ fontSize: 12.5, color: "var(--nvm-soft)" }} role="status" aria-live="polite">
              {statusNote}
            </span>
            <div style={{ display: "flex", flexWrap: "wrap", gap: 10 }}>
              <span className="nvm-mono" style={{ fontSize: 10, color: "#7cd3ff" }}>
                ● Seed
              </span>
              {Object.entries(GENRE_COLORS)
                .slice(0, 6)
                .map(([genre, color]) => (
                  <span
                    key={genre}
                    className="nvm-mono"
                    style={{ fontSize: 10, color, textTransform: "capitalize" }}
                  >
                    ● {genre}
                  </span>
                ))}
            </div>
          </div>
        </div>

        {/* Right Inspector Panel: Node Details or Edge Similarity Explanation */}
        <aside
          className="nvm-glass nvm-universe-inspector"
          aria-label="Graph Selection Inspector"
          style={{
            padding: 20,
            display: "flex",
            flexDirection: "column",
            gap: 16,
            maxHeight: isFullscreen ? "calc(100dvh - 32px)" : "clamp(650px, calc(100dvh - 160px), 1000px)",
            overflowY: "auto",
          }}
        >
          {!selection && (
            <div style={{ textAlign: "center", padding: "36px 12px", color: "var(--nvm-muted)" }}>
              <Network size={28} style={{ margin: "0 auto 12px", color: "var(--nvm-accent-bright)" }} />
              <p style={{ fontSize: 13.5, margin: 0 }}>
                Select any movie node to view its details and expand connections, or select an edge
                to inspect its similarity breakdown.
              </p>
            </div>
          )}

          {selection?.kind === "node" && (
            <div style={{ display: "grid", gap: 14 }}>
              <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between" }}>
                <span className="nvm-mono" style={{ color: isSelectedSeed ? "var(--nvm-cyan)" : "var(--nvm-magenta)" }}>
                  {isSelectedSeed ? "Seed Anchor" : "Selected Movie"}
                </span>

              </div>

              {selectedMovieLoading ? (
                <div className="nvm-skeleton" style={{ height: 220, borderRadius: 16 }} />
              ) : (
                <>
                  <div style={{ display: "flex", gap: 14, alignItems: "flex-start" }}>
                    <div
                      style={{
                        width: 88,
                        aspectRatio: "2 / 3",
                        borderRadius: 12,
                        overflow: "hidden",
                        flexShrink: 0,
                        border: "1px solid var(--nvm-line)",
                        background: "var(--nvm-surface)",
                      }}
                    >
                      {resolvePosterUrl(selectedMovie?.poster_url) &&
                        resolvePosterUrl(selectedMovie?.poster_url) !== failedPosterUrl ? (
                        <img
                          src={resolvePosterUrl(selectedMovie?.poster_url) ?? ""}
                          alt={selectedMovie?.title ?? selectedNodeMeta?.label ?? "Movie poster"}
                          onError={() => setFailedPosterUrl(resolvePosterUrl(selectedMovie?.poster_url))}
                          style={{ width: "100%", height: "100%", objectFit: "cover" }}
                        />
                      ) : (
                        <MoviePosterFallback
                          title={selectedMovie?.title ?? selectedNodeMeta?.label ?? "Movie"}
                          genre={selectedNodeMeta?.genre}
                        />
                      )}
                    </div>

                    <div style={{ minWidth: 0 }}>
                      <h2 className="nvm-h3" style={{ fontSize: 18 }}>
                        {selectedMovie?.title ?? selectedNodeMeta?.label ?? `Movie #${selection.nodeId}`}
                      </h2>
                      <div className="nvm-mono" style={{ color: "var(--nvm-muted)", marginTop: 6 }}>
                        {selectedMovie?.release_year ?? "Year N/A"} ·{" "}
                        {formatRuntime(selectedMovie?.runtime)}
                      </div>
                      <div className="nvm-mono" style={{ color: "#ffd23f", marginTop: 4 }}>
                        ★ {formatRating(selectedMovie?.vote_average)}
                      </div>
                      <div style={{ display: "flex", flexWrap: "wrap", gap: 5, marginTop: 8 }}>
                        {(selectedMovie?.genres ?? (selectedNodeMeta?.genre ? [selectedNodeMeta.genre] : [])).map(
                          (g) => (
                            <span key={g} className="nvm-genre-pill">
                              {g}
                            </span>
                          )
                        )}
                      </div>
                    </div>
                  </div>

                  {selectedMovie?.overview && (
                    <p style={{ fontSize: 13.5, color: "var(--nvm-soft)", lineHeight: 1.55, margin: 0 }}>
                      {selectedMovie.overview}
                    </p>
                  )}

                  {selectedMovie?.directors && selectedMovie.directors.length > 0 && (
                    <div style={{ fontSize: 12.5, color: "var(--nvm-muted)" }}>
                      <strong style={{ color: "var(--nvm-ink)" }}>Director:</strong>{" "}
                      {selectedMovie.directors.join(", ")}
                    </div>
                  )}

                  {selectedMovie?.cast && selectedMovie.cast.length > 0 && (
                    <div style={{ fontSize: 12.5, color: "var(--nvm-muted)" }}>
                      <strong style={{ color: "var(--nvm-ink)" }}>Cast:</strong>{" "}
                      {selectedMovie.cast.slice(0, 4).join(", ")}
                    </div>
                  )}
                </>
              )}

              <div style={{ display: "grid", gap: 9, paddingTop: 6 }}>
                <button
                  type="button"
                  className="nvm-btn nvm-btn-primary"
                  disabled={expanding || isSelectedSeed || nodeCount >= MAX_GRAPH_NODES}
                  onClick={() => handleExpandNode(selection.nodeId)}
                >
                  {expanding ? (
                    <Loader2 size={14} style={{ animation: "nvm-spin 0.9s linear infinite" }} />
                  ) : (
                    <Expand size={14} />
                  )}
                  {isSelectedSeed
                    ? "Seed Node Cannot Expand"
                    : "Expand Movie Connections"}
                </button>

                {!isSelectedSeed && (
                  <button
                    type="button"
                    className="nvm-btn nvm-btn-outline"
                    onClick={() => navigate(`/universe/${selection.nodeId}`)}
                  >
                    <Sparkles size={14} /> Start Fresh Graph From Here
                  </button>
                )}

                <Link
                  to={`/movie/${selection.nodeId}`}
                  className="nvm-btn nvm-btn-ghost"
                  style={{ display: "inline-flex", justifyContent: "center", gap: 6 }}
                >
                  <ExternalLink size={14} /> Open Full Movie Details
                </Link>
              </div>
            </div>
          )}

          {selection?.kind === "edge" && (
            <ExplanationPanel
              sourceTitle={
                nodeMetaRef.current.get(selection.sourceId)?.label ?? `#${selection.sourceId}`
              }
              targetTitle={
                nodeMetaRef.current.get(selection.targetId)?.label ?? `#${selection.targetId}`
              }
              explanation={selection.explanation}
              loading={explainLoading}
            />
          )}
        </aside>
      </div>

      <style>{`
        @media (max-width: 1020px) {
          .nvm-universe-layout {
            grid-template-columns: 1fr !important;
          }
          .nvm-universe-canvas-card {
            height: clamp(420px, 64dvh, 620px) !important;
          }
          .nvm-universe-inspector {
            max-height: none !important;
          }
          .nvm-universe-layout:fullscreen {
            overflow-y: auto;
          }
        }
      `}</style>
    </div>
  );
}
