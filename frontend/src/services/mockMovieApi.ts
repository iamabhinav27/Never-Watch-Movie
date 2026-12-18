import {
  buildDynamicMockGraph,
  buildExplanation,
  buildMockExpansion,
  MOCK_MOVIE_BY_ID,
  MOCK_MOVIES,
  type MockMovieRecord,
} from "../mocks/fixtures";
import type {
  ExpandGraphResponse,
  ExplainEndpointResponse,
  HealthResponse,
  InitialGraphResponse,
  Movie,
  MovieSearchResponse,
  PreferenceContribution,
  QuestionnaireRequest,
  RecommendationListResponse,
  RecommendedMovie,
} from "../types/movie";
import { ApiError, type MovieApiService } from "./movieApi";

const delay = (ms = 180) =>
  new Promise<void>((resolve) => {
    window.setTimeout(resolve, ms);
  });

function stripMockOnly(movie: MockMovieRecord): Movie {
  const { moods: _m, keywords: _k, primary_genre: _p, ...rest } = movie;
  return rest;
}

function normalizeTitle(val: string): string {
  return val
    .toLowerCase()
    .replace(/[^\p{L}\p{N}]+/gu, " ")
    .trim();
}

export class MockMovieApiService implements MovieApiService {
  readonly mode = "mock" as const;
  readonly baseUrl: string;

  constructor(baseUrl: string) {
    this.baseUrl = baseUrl;
  }

  async getHealth(): Promise<HealthResponse> {
    await delay(80);
    return {
      status: "healthy (mock fixture mode)",
      catalog_size: MOCK_MOVIES.length,
      indexed_movies: MOCK_MOVIES.length,
      embedding_shape: [MOCK_MOVIES.length, 384],
      future_catalog_target: 10000,
      provenance: "Reviewed Stage 7 mock fixtures matching FastAPI V2 schemas",
      graph_engine: "loaded",
      graph_candidates: MOCK_MOVIES.length,
    };
  }

  async searchMovies(query: string, limit = 10): Promise<MovieSearchResponse> {
    await delay(140);
    const trimmed = query.trim();
    if (!trimmed) {
      return { query, status: "not_found", count: 0, results: [] };
    }

    // Replicate backend SearchEngine behavior: parse optional "(YYYY)" suffix and prioritize exact matches
    let searchTerm = trimmed;
    let yearFilter: number | null = null;
    const yearMatch = trimmed.match(/^(.*?)\s*\((\d{4})\)\s*$/);
    if (yearMatch) {
      searchTerm = yearMatch[1];
      yearFilter = Number(yearMatch[2]);
    }

    const q = normalizeTitle(searchTerm);
    if (!q) {
      return { query, status: "not_found", count: 0, results: [] };
    }

    const pool = MOCK_MOVIES.filter((m) =>
      yearFilter !== null ? m.release_year === yearFilter : true
    );

    const exact = pool.filter((m) => {
      const t = normalizeTitle(m.title);
      const o = normalizeTitle(m.original_title ?? "");
      return t === q || o === q;
    });

    const partial =
      exact.length > 0
        ? []
        : pool.filter((m) => {
            const t = normalizeTitle(m.title);
            const o = normalizeTitle(m.original_title ?? "");
            return t.includes(q) || o.includes(q);
          });

    const chosen = (exact.length > 0 ? exact : partial).slice(0, limit);
    return {
      query: trimmed,
      status: chosen.length > 0 ? "ok" : "not_found",
      count: chosen.length,
      results: chosen.map(stripMockOnly),
    };
  }

  async getMovieDetails(movieId: number): Promise<Movie> {
    await delay(100);
    const movie = MOCK_MOVIE_BY_ID.get(movieId);
    if (!movie) {
      throw new ApiError("Movie not found", 404, "Movie not found");
    }
    return stripMockOnly(movie);
  }

  async getPopularMovies(limit = 10): Promise<RecommendationListResponse> {
    await delay(120);
    const sorted = [...MOCK_MOVIES]
      .filter((m) => (m.vote_count ?? 0) >= 100)
      .sort(
        (a, b) =>
          (b.weighted_rating ?? 0) - (a.weighted_rating ?? 0) ||
          (b.vote_count ?? 0) - (a.vote_count ?? 0)
      )
      .slice(0, limit);

    return {
      status: "ok",
      count: sorted.length,
      results: sorted.map((m) => ({
        ...stripMockOnly(m),
        score: Math.min(1, (m.weighted_rating ?? 6.5) / 10),
      })),
    };
  }

  async getGenreRecommendations(
    genres: string[],
    limit = 10
  ): Promise<RecommendationListResponse> {
    await delay(140);
    const requested = new Set(genres.map((g) => g.trim().toLowerCase()).filter(Boolean));
    if (requested.size === 0) {
      throw new ApiError("Invalid genres", 400, "Select at least one genre");
    }

    const scored = MOCK_MOVIES.map((m) => {
      const mGenres = new Set(m.genres.map((g) => g.toLowerCase()));
      const inter = [...requested].filter((g) => mGenres.has(g)).length;
      if (inter === 0) return null;
      const union = new Set([...requested, ...mGenres]).size;
      const jaccard = inter / union;
      const quality = (m.weighted_rating ?? 6) / 10;
      const score = 0.7 * jaccard + 0.3 * quality;
      return { movie: m, score };
    })
      .filter((x): x is { movie: MockMovieRecord; score: number } => x !== null)
      .sort((a, b) => b.score - a.score)
      .slice(0, limit);

    return {
      status: "ok",
      count: scored.length,
      results: scored.map((item) => ({
        ...stripMockOnly(item.movie),
        score: Number(item.score.toFixed(4)),
      })),
    };
  }

  async getSimilarMovies(
    movieId: number,
    limit = 10
  ): Promise<RecommendationListResponse> {
    await delay(140);
    const source = MOCK_MOVIE_BY_ID.get(movieId);
    if (!source) {
      throw new ApiError("Movie not found", 404, "Movie not found");
    }
    const ranked = MOCK_MOVIES.filter((m) => m.movie_id !== movieId)
      .map((m) => ({
        movie: m,
        score: buildExplanation(source, m).score,
      }))
      .filter((x) => x.score >= 0.15)
      .sort((a, b) => b.score - a.score)
      .slice(0, limit);

    return {
      status: "ok",
      count: ranked.length,
      results: ranked.map((item) => ({
        ...stripMockOnly(item.movie),
        score: Number(item.score.toFixed(4)),
      })),
    };
  }

  async submitQuestionnaire(
    preferences: QuestionnaireRequest
  ): Promise<RecommendationListResponse> {
    await delay(260);
    const weights = {
      genre: 0.3,
      storyline: 0.25,
      mood: 0.2,
      quality: 0.15,
      favorite_movie: 0.1,
    };

    const fav = preferences.favorite_movie_id
      ? MOCK_MOVIE_BY_ID.get(preferences.favorite_movie_id) ?? null
      : null;
    if (preferences.favorite_movie_id && !fav) {
      throw new ApiError("Favorite movie not found", 404, "Movie not found");
    }

    const reqGenres = new Set(preferences.genres.map((g) => g.toLowerCase()));
    const reqMoods = new Set(preferences.moods.map((m) => m.toLowerCase()));
    const reqLangs = new Set(preferences.languages.map((l) => l.toLowerCase()));
    const storyTokens = (preferences.storyline ?? "")
      .toLowerCase()
      .split(/[^a-z0-9]+/)
      .filter((t) => t.length >= 3);

    const results: RecommendedMovie[] = [];

    for (const movie of MOCK_MOVIES) {
      if (fav && movie.movie_id === fav.movie_id) continue;
      if (
        preferences.min_runtime !== null &&
        (movie.runtime ?? 0) < preferences.min_runtime
      ) {
        continue;
      }
      if (
        preferences.max_runtime !== null &&
        (movie.runtime ?? 999) > preferences.max_runtime
      ) {
        continue;
      }
      if (
        preferences.min_year !== null &&
        (movie.release_year ?? 0) < preferences.min_year
      ) {
        continue;
      }
      if (
        preferences.max_year !== null &&
        (movie.release_year ?? 9999) > preferences.max_year
      ) {
        continue;
      }
      if (
        preferences.min_rating !== null &&
        (movie.vote_average ?? 0) < preferences.min_rating
      ) {
        continue;
      }
      if (
        reqLangs.size > 0 &&
        !reqLangs.has((movie.original_language ?? "").toLowerCase())
      ) {
        continue;
      }

      const mGenres = new Set(movie.genres.map((g) => g.toLowerCase()));
      let genreScore = 0;
      if (reqGenres.size > 0) {
        const inter = [...reqGenres].filter((g) => mGenres.has(g)).length;
        if (inter === 0) continue;
        genreScore = inter / new Set([...reqGenres, ...mGenres]).size;
      }

      const compRaw: Record<string, number> = {
        quality: Math.min(1, (movie.weighted_rating ?? 6.5) / 10),
      };
      if (reqGenres.size > 0) compRaw.genre = genreScore;

      if (storyTokens.length > 0) {
        const hay = `${movie.title} ${movie.overview ?? ""} ${movie.keywords.join(" ")}`.toLowerCase();
        const hits = storyTokens.filter((tok) => hay.includes(tok)).length;
        compRaw.storyline = Math.min(1, 0.14 + (hits / storyTokens.length) * 0.86);
      }

      if (reqMoods.size > 0) {
        const mMoods = new Set(movie.moods.map((m) => m.toLowerCase()));
        const inter = [...reqMoods].filter((m) => mMoods.has(m)).length;
        const union = new Set([...reqMoods, ...mMoods]).size;
        compRaw.mood = union ? Math.max(0.12, inter / union) : 0.12;
      }

      if (fav) {
        compRaw.favorite_movie = buildExplanation(fav, movie).score;
      }

      const activeKeys = Object.keys(compRaw) as Array<keyof typeof weights>;
      const denom = activeKeys.reduce((s, k) => s + weights[k], 0);
      const contributions: Record<string, PreferenceContribution> = {};
      let totalScore = 0;
      for (const k of activeKeys) {
        const effWeight = weights[k] / denom;
        const contrib = effWeight * compRaw[k];
        contributions[k] = {
          score: compRaw[k],
          weight: effWeight,
          contribution: contrib,
        };
        totalScore += contrib;
      }

      const prefKeys = activeKeys.filter((k) => k !== "quality");
      const prefRel =
        prefKeys.length > 0
          ? prefKeys.reduce((s, k) => s + contributions[k].contribution, 0) /
            prefKeys.reduce((s, k) => s + contributions[k].weight, 0)
          : null;

      results.push({
        ...stripMockOnly(movie),
        score: Number(totalScore.toFixed(4)),
        preference_relevance: prefRel !== null ? Number(prefRel.toFixed(4)) : null,
        contributions,
      });
    }

    results.sort((a, b) => b.score - a.score);
    const limited = results.slice(0, preferences.limit || 10);

    return {
      status: "ok",
      count: limited.length,
      results: limited,
    };
  }

  async getInitialGraph(movieId: number): Promise<InitialGraphResponse> {
    await delay(160);
    if (!MOCK_MOVIE_BY_ID.has(movieId)) {
      throw new ApiError(
        "Movie unavailable in showcase graph",
        404,
        "Movie unavailable in showcase graph"
      );
    }
    return buildDynamicMockGraph(movieId);
  }

  async expandGraph(
    movieId: number,
    seedId: number,
    visibleIds: number[]
  ): Promise<ExpandGraphResponse> {
    await delay(160);
    if (!MOCK_MOVIE_BY_ID.has(movieId) || !MOCK_MOVIE_BY_ID.has(seedId)) {
      throw new ApiError(
        "Movie unavailable in showcase graph",
        404,
        "Movie unavailable in showcase graph"
      );
    }
    return buildMockExpansion(movieId, seedId, visibleIds);
  }

  async explainEdge(
    sourceId: number,
    targetId: number
  ): Promise<ExplainEndpointResponse> {
    await delay(100);
    const a = MOCK_MOVIE_BY_ID.get(sourceId);
    const b = MOCK_MOVIE_BY_ID.get(targetId);
    if (!a || !b) {
      throw new ApiError(
        "Movie unavailable in showcase graph",
        404,
        "Movie unavailable in showcase graph"
      );
    }
    // Check if present in Spider-Man snapshot first so numbers match identically
    const existing = buildDynamicMockGraph(sourceId).edges.find(
      (e) =>
        (e.from === sourceId && e.to === targetId) ||
        (e.from === targetId && e.to === sourceId)
    );
    const exp = existing?.explanation ?? buildExplanation(a, b);
    return {
      source_id: sourceId,
      target_id: targetId,
      ...exp,
    };
  }
}
