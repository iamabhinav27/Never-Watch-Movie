import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it } from "vitest";
import { ExplanationPanel } from "../components/ExplanationPanel";
import { ApiModeProvider } from "../context/ApiModeContext";
import { SPIDER_MAN_INITIAL_GRAPH } from "../mocks/fixtures";
import { HomePage } from "../pages/HomePage";
import { NotFoundPage } from "../pages/NotFoundPage";
import { QuestionnairePage } from "../pages/QuestionnairePage";
import { MockMovieApiService } from "../services/mockMovieApi";
import { computeGraphMerge, MAX_GRAPH_NODES, stableEdgeId } from "../utils/graphHelpers";

describe("Graph helpers", () => {
  it("creates symmetric stable edge IDs", () => {
    expect(stableEdgeId(557, 558)).toBe("557:558");
    expect(stableEdgeId(558, 557)).toBe("557:558");
  });

  it("deduplicates nodes/edges and enforces the 100-node limit", () => {
    const existingNodes = new Set(Array.from({ length: 98 }, (_, i) => i + 1));
    const existingEdges = new Set(["1:2"]);
    const merge = computeGraphMerge(
      existingNodes,
      existingEdges,
      [
        { id: 1, label: "Dup", genre: "Action", color: "#ef4444" },
        { id: 201, label: "New 1", genre: "Action", color: "#ef4444" },
        { id: 202, label: "New 2", genre: "Action", color: "#ef4444" },
        { id: 203, label: "Over Limit", genre: "Action", color: "#ef4444" },
      ],
      [
        { from: 1, to: 2, score: 0.5 },
        { from: 2, to: 1, score: 0.5 },
        { from: 1, to: 201, score: 0.42 },
        { from: 1, to: 203, score: 0.35 },
      ],
      MAX_GRAPH_NODES
    );

    expect(merge.addedNodes.map((n) => n.id)).toEqual([201, 202]);
    expect(merge.addedEdges.map((e) => stableEdgeId(e.from, e.to))).toEqual(["1:201"]);
    expect(merge.reachedNodeLimit).toBe(true);
  });
});

describe("MockMovieApiService", () => {
  const api = new MockMovieApiService("http://127.0.0.1:8001");

  it("prioritizes exact matches on search without inventing results", async () => {
    const exact = await api.searchMovies("Spider-Man");
    expect(exact.status).toBe("ok");
    expect(exact.results.map((r) => r.movie_id)).toEqual([557]);

    const empty = await api.searchMovies("zzzznonexistentmoviezzzz");
    expect(empty.status).toBe("not_found");
    expect(empty.results).toHaveLength(0);
  });

  it("computes questionnaire recommendations with contributions", async () => {
    const res = await api.submitQuestionnaire({
      genres: ["Animation"],
      moods: ["Feel-good"],
      storyline: "ocean adventure",
      languages: ["en"],
      min_runtime: null,
      max_runtime: 120,
      min_year: 1995,
      max_year: 2020,
      min_rating: 7.0,
      favorite_movie_id: null,
      limit: 10,
    });
    expect(res.status).toBe("ok");
    expect(res.count).toBeGreaterThan(0);
    expect(res.results[0].contributions).toBeDefined();
  });

  it("returns Spider-Man multi-level graph and prevents seed expansion", async () => {
    const graph = await api.getInitialGraph(557);
    expect(graph.seed_id).toBe(557);
    expect(graph.nodes.length).toBeGreaterThan(6);
    expect(graph.edges.some((e) => e.from !== 557 && e.to !== 557)).toBe(true);

    const seedExpand = await api.expandGraph(
      557,
      557,
      graph.nodes.map((n) => n.id)
    );
    expect(seedExpand.nodes).toHaveLength(0);

    const branchExpand = await api.expandGraph(
      558,
      557,
      graph.nodes.map((n) => n.id)
    );
    expect(branchExpand.nodes.length).toBeGreaterThan(0);
  });
});

describe("UI Components & Pages", () => {
  it("renders HomePage with tagline and primary CTAs", async () => {
    render(
      <ApiModeProvider>
        <MemoryRouter>
          <HomePage />
        </MemoryRouter>
      </ApiModeProvider>
    );

    expect(screen.getByText(/One movie\./i)).toBeInTheDocument();
    expect(screen.getByText(/Endless connections\./i)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /Find My Movie/i })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /Explore Movie Universe/i })).toBeInTheDocument();

    await waitFor(() => {
      expect(screen.getByText("Popular Movie Collections")).toBeInTheDocument();
    });
  });

  it("navigates through Questionnaire steps and allows skipping", () => {
    render(
      <ApiModeProvider>
        <MemoryRouter>
          <QuestionnairePage />
        </MemoryRouter>
      </ApiModeProvider>
    );

    expect(screen.getByText("Preferred Genres")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /Skip/i }));
    expect(screen.getByText("Preferred Mood")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /Back/i }));
    expect(screen.getByText("Preferred Genres")).toBeInTheDocument();
  });

  it("renders ExplanationPanel with all 6 backend similarity components", () => {
    const firstEdge = SPIDER_MAN_INITIAL_GRAPH.edges[0];
    render(
      <ExplanationPanel
        sourceTitle="Spider-Man"
        targetTitle="Spider-Man 2"
        explanation={firstEdge.explanation!}
      />
    );

    expect(screen.getByText(/Spider-Man ↔ Spider-Man 2/)).toBeInTheDocument();
    expect(screen.getByText("Plot Semantics")).toBeInTheDocument();
    expect(screen.getByText("Genre Overlap")).toBeInTheDocument();
    expect(screen.getByText("Story Keywords")).toBeInTheDocument();
    expect(screen.getByText("Director")).toBeInTheDocument();
    expect(screen.getByText("Cast Overlap")).toBeInTheDocument();
    expect(screen.getByText("Movie Collection")).toBeInTheDocument();
  });

  it("renders NotFoundPage recovery links", () => {
    render(
      <MemoryRouter>
        <NotFoundPage />
      </MemoryRouter>
    );
    expect(screen.getByText(/404/i)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /Return Home/i })).toBeInTheDocument();
  });
});
