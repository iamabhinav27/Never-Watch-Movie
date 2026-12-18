import React from "react";
import type { ApiMode } from "../types/movie";
import { LiveMovieApiService } from "../services/liveMovieApi";
import { MockMovieApiService } from "../services/mockMovieApi";

import {
  getConfiguredBaseUrl,
  getDefaultApiMode,
  type MovieApiService,
} from "../services/movieApi";


interface ApiModeContextValue {
  mode: ApiMode;
  baseUrl: string;
  setBaseUrl: (url: string) => void;
  api: MovieApiService;
}


const ApiModeContext =
  React.createContext<ApiModeContextValue | null>(null);


export function ApiModeProvider({
  children,
}: {
  children: React.ReactNode;
}) {
  const mode = getDefaultApiMode();

  const [baseUrl, setBaseUrlState] =
    React.useState(getConfiguredBaseUrl);

  const setBaseUrl = React.useCallback((next: string) => {
    const cleaned =
      next.trim().replace(/\/+$/, "") ||
      getConfiguredBaseUrl();

    setBaseUrlState(cleaned);
  }, []);

  const api = React.useMemo<MovieApiService>(() => {
    if (import.meta.env.MODE === "test") {
      return new MockMovieApiService(baseUrl);
    }

    return new LiveMovieApiService(baseUrl);
  }, [baseUrl]);

  const value = React.useMemo(
    () => ({
      mode,
      baseUrl,
      setBaseUrl,
      api,
    }),
    [mode, baseUrl, setBaseUrl, api]
  );

  return (
    <ApiModeContext.Provider value={value}>
      {children}
    </ApiModeContext.Provider>
  );
}


export function useMovieApi(): ApiModeContextValue {
  const ctx = React.useContext(ApiModeContext);

  if (!ctx) {
    throw new Error(
      "useMovieApi must be used inside ApiModeProvider"
    );
  }

  return ctx;
}