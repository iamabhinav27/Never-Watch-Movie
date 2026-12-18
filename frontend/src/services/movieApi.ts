import type {
  ApiMode,
  ExpandGraphResponse,
  ExplainEndpointResponse,
  HealthResponse,
  InitialGraphResponse,
  Movie,
  MovieSearchResponse,
  QuestionnaireRequest,
  RecommendationListResponse,
} from "../types/movie";

export class ApiError extends Error {
  status: number;
  detail: string;

  constructor(message: string, status = 500, detail?: string) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.detail = detail ?? message;
  }
}

export interface MovieApiService {
  readonly mode: ApiMode;
  readonly baseUrl: string;
  getHealth(): Promise<HealthResponse>;
  searchMovies(query: string, limit?: number): Promise<MovieSearchResponse>;
  getMovieDetails(movieId: number): Promise<Movie>;
  getPopularMovies(limit?: number): Promise<RecommendationListResponse>;
  getGenreRecommendations(genres: string[], limit?: number): Promise<RecommendationListResponse>;
  getSimilarMovies(movieId: number, limit?: number): Promise<RecommendationListResponse>;
  submitQuestionnaire(preferences: QuestionnaireRequest): Promise<RecommendationListResponse>;
  getInitialGraph(movieId: number): Promise<InitialGraphResponse>;
  expandGraph(
    movieId: number,
    seedId: number,
    visibleIds: number[]
  ): Promise<ExpandGraphResponse>;
  explainEdge(sourceId: number, targetId: number): Promise<ExplainEndpointResponse>;
}

const DEFAULT_BASE_URL = "http://127.0.0.1:8001";

export function getConfiguredBaseUrl(): string {
  const envUrl = import.meta.env?.VITE_API_BASE_URL;
  if (typeof envUrl === "string" && envUrl.trim()) {
    return envUrl.trim().replace(/\/+$/, "");
  }
  return DEFAULT_BASE_URL;
}

export function getDefaultApiMode(): ApiMode {
  return import.meta.env.MODE === "test"
    ? "mock"
    : "live";
}
