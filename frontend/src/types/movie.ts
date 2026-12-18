export interface Movie {
  movie_id: number;
  title: string;
  original_title?: string | null;
  overview?: string | null;
  genres: string[];
  cast: string[];
  directors: string[];
  release_year?: number | null;
  release_date?: string | null;
  runtime?: number | null;
  original_language?: string | null;
  vote_average?: number | null;
  vote_count?: number | null;
  weighted_rating?: number | null;
  poster_url?: string | null;
  backdrop_path?: string | null;
  tagline?: string | null;
  collection_id?: number | null;
  certification_in?: string[] | string | null;
  certification_us?: string[] | string | null;
}

export interface PreferenceContribution {
  score: number;
  weight: number;
  contribution: number;
}

export interface RecommendedMovie extends Movie {
  score: number;
  preference_relevance?: number | null;
  contributions?: Record<string, PreferenceContribution>;
}

export interface MovieSearchResponse {
  query: string;
  status: "ok" | "not_found";
  count: number;
  results: Movie[];
}

export interface RecommendationListResponse {
  status: string;
  count: number;
  results: RecommendedMovie[];
  method?: string;
}

export interface QuestionnaireRequest {
  genres: string[];
  moods: string[];
  storyline: string | null;
  languages: string[];
  min_runtime: number | null;
  max_runtime: number | null;
  min_year: number | null;
  max_year: number | null;
  min_rating: number | null;
  favorite_movie_id: number | null;
  limit: number;
}

export interface SimilarityComponentBreakdown {
  similarity: number;
  effective_weight: number;
  contribution: number;
}

export type SimilarityComponentKey =
  | "plot"
  | "genre"
  | "keywords"
  | "director"
  | "cast"
  | "collection";

export interface EdgeExplanation {
  score: number;
  components: Record<SimilarityComponentKey, SimilarityComponentBreakdown>;
}

export interface GraphNodePayload {
  id: number;
  label: string;
  genre: string;
  color: string;
  depth?: number;
}

export interface GraphEdgePayload {
  from: number;
  to: number;
  score: number;
  explanation?: EdgeExplanation;
}

export interface InitialGraphResponse {
  schema_version: number;
  seed_id: number;
  nodes: GraphNodePayload[];
  edges: GraphEdgePayload[];
  scoring?: {
    base_weights: Record<string, number>;
    base_weight: number;
    collection_weight: number;
    note: string;
  };
}

export interface ExpandGraphResponse {
  source_id: number;
  nodes: GraphNodePayload[];
  edges: GraphEdgePayload[];
}

export interface ExplainEndpointResponse extends EdgeExplanation {
  source_id: number;
  target_id: number;
}

export interface HealthResponse {
  status: string;
  catalog_size: number;
  indexed_movies: number;
  embedding_shape: number[];
  future_catalog_target: number;
  provenance: string;
  graph_engine: string;
  graph_candidates: number;
}

export type ApiMode = "mock" | "live";
