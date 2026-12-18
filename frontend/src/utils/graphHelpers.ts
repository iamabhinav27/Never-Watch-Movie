import type {
  EdgeExplanation,
  GraphEdgePayload,
  GraphNodePayload,
  Movie,
} from "../types/movie";
import { resolvePosterUrl } from "./movieFormat";

export const MAX_GRAPH_NODES = 100;

export function stableEdgeId(a: number, b: number): string {
  return `${Math.min(a, b)}:${Math.max(a, b)}`;
}

export interface GraphMergeResult {
  addedNodes: GraphNodePayload[];
  addedEdges: GraphEdgePayload[];
  reachedNodeLimit: boolean;
}

/**
 * Computes deduplicated nodes and edges to merge into an active Cytoscape graph,
 * enforcing stable undirected edge IDs and the 100-node ceiling.
 */
export function computeGraphMerge(
  existingNodeIds: Set<number>,
  existingEdgeIds: Set<string>,
  incomingNodes: GraphNodePayload[],
  incomingEdges: GraphEdgePayload[],
  maxNodes = MAX_GRAPH_NODES
): GraphMergeResult {
  const nextNodeIds = new Set(existingNodeIds);
  const nextEdgeIds = new Set(existingEdgeIds);
  const addedNodes: GraphNodePayload[] = [];
  const addedEdges: GraphEdgePayload[] = [];
  let reachedNodeLimit = existingNodeIds.size >= maxNodes;

  for (const node of incomingNodes) {
    if (nextNodeIds.has(node.id)) continue;
    if (nextNodeIds.size >= maxNodes) {
      reachedNodeLimit = true;
      break;
    }
    nextNodeIds.add(node.id);
    addedNodes.push(node);
  }

  for (const edge of incomingEdges) {
    if (edge.from === edge.to) continue;
    if (!nextNodeIds.has(edge.from) || !nextNodeIds.has(edge.to)) continue;
    const eid = stableEdgeId(edge.from, edge.to);
    if (nextEdgeIds.has(eid)) continue;
    nextEdgeIds.add(eid);
    addedEdges.push(edge);
  }

  return { addedNodes, addedEdges, reachedNodeLimit };
}

export const SIMILARITY_COMPONENT_META: Array<{
  key: keyof EdgeExplanation["components"];
  label: string;
  color: string;
}> = [
  { key: "plot", label: "Plot Semantics", color: "#8f5bff" },
  { key: "genre", label: "Genre Overlap", color: "#14b8a6" },
  { key: "keywords", label: "Story Keywords", color: "#7cd3ff" },
  { key: "director", label: "Director", color: "#ff4fd2" },
  { key: "cast", label: "Cast Overlap", color: "#f97316" },
  { key: "collection", label: "Movie Collection", color: "#22c55e" },
];

export function nodePosterForCytoscape(movie?: Movie | null): string | null {
  if (!movie) return null;
  return resolvePosterUrl(movie.poster_url);
}
