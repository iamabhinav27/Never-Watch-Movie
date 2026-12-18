import type {
  ExpandGraphResponse,
  ExplainEndpointResponse,
  HealthResponse,
  InitialGraphResponse,
  Movie,
  MovieSearchResponse,
  QuestionnaireRequest,
  RecommendationListResponse,
} from "../types/movie";
import { ApiError, type MovieApiService } from "./movieApi";

export class LiveMovieApiService implements MovieApiService {
  readonly mode = "live" as const;
  readonly baseUrl: string;

  constructor(baseUrl: string) {
    this.baseUrl = baseUrl.replace(/\/+$/, "");
  }

  private async request<T>(path: string, init?: RequestInit): Promise<T> {
    const controller = new AbortController();
    const timeout = window.setTimeout(() => controller.abort(), 15000);
    try {
      const response = await fetch(`${this.baseUrl}${path}`, {
        ...init,
        signal: controller.signal,
        headers: {
          "Content-Type": "application/json",
          ...(init?.headers ?? {}),
        },
      });
      if (!response.ok) {
        let detail = `HTTP ${response.status}`;
        try {
          const errJson = (await response.json()) as { detail?: string };
          if (errJson?.detail) detail = errJson.detail;
        } catch {
          // ignore non-json error bodies
        }
        throw new ApiError(detail, response.status, detail);
      }
      return (await response.json()) as T;
    } catch (error) {
      if (error instanceof ApiError) throw error;
      if (error instanceof DOMException && error.name === "AbortError") {
        throw new ApiError("Request timed out connecting to the backend API.", 504);
      }
      throw new ApiError(
`Unable to reach Never Watch Movie API at ${this.baseUrl}. Verify the FastAPI server is running.`,        0
      );
    } finally {
      window.clearTimeout(timeout);
    }
  }

  getHealth(): Promise<HealthResponse> {
    return this.request<HealthResponse>("/health");
  }

  searchMovies(query: string, limit = 10): Promise<MovieSearchResponse> {
    const params = new URLSearchParams({
      q: query.trim(),
      limit: String(limit),
    });
    return this.request<MovieSearchResponse>(`/movies/search?${params.toString()}`);
  }

  getMovieDetails(movieId: number): Promise<Movie> {
    return this.request<Movie>(`/movies/${movieId}`);
  }

  getPopularMovies(limit = 10): Promise<RecommendationListResponse> {
    return this.request<RecommendationListResponse>(`/recommend/popular?limit=${limit}`);
  }

  getGenreRecommendations(
    genres: string[],
    limit = 10
  ): Promise<RecommendationListResponse> {
    const params = new URLSearchParams({
      genre: genres.join(","),
      limit: String(limit),
    });
    return this.request<RecommendationListResponse>(`/recommend/genre?${params.toString()}`);
  }

  getSimilarMovies(movieId: number, limit = 10): Promise<RecommendationListResponse> {
    return this.request<RecommendationListResponse>(
      `/recommend/similar/${movieId}?limit=${limit}`
    );
  }

  submitQuestionnaire(
    preferences: QuestionnaireRequest
  ): Promise<RecommendationListResponse> {
    return this.request<RecommendationListResponse>("/recommend/questionnaire", {
      method: "POST",
      body: JSON.stringify(preferences),
    });
  }

  getInitialGraph(movieId: number): Promise<InitialGraphResponse> {
    return this.request<InitialGraphResponse>(`/graph/${movieId}`);
  }

  expandGraph(
    movieId: number,
    seedId: number,
    visibleIds: number[]
  ): Promise<ExpandGraphResponse> {
    return this.request<ExpandGraphResponse>(`/graph/expand/${movieId}`, {
      method: "POST",
      body: JSON.stringify({
        seed_id: seedId,
        visible_ids: visibleIds,
      }),
    });
  }

  explainEdge(sourceId: number, targetId: number): Promise<ExplainEndpointResponse> {
    const params = new URLSearchParams({
      source_id: String(sourceId),
      target_id: String(targetId),
    });
    return this.request<ExplainEndpointResponse>(`/graph/explain?${params.toString()}`);
  }
}
