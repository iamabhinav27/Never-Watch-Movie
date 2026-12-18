import type { Movie } from "../types/movie";

const TMDB_IMAGE_BASE = "https://image.tmdb.org/t/p";

export function resolveBackdropUrl(backdropPath?: string | null): string | null {
  if (!backdropPath) return null;
  if (backdropPath.startsWith("http") || backdropPath.startsWith("data:")) {
    return backdropPath;
  }
  if (backdropPath.startsWith("/")) {
    return `${TMDB_IMAGE_BASE}/w1280${backdropPath}`;
  }
  return backdropPath;
}

export function resolvePosterUrl(posterUrl?: string | null): string | null {
  if (!posterUrl) return null;
  if (posterUrl.startsWith("http") || posterUrl.startsWith("data:")) {
    return posterUrl;
  }
  if (posterUrl.startsWith("/")) {
    return `${TMDB_IMAGE_BASE}/w342${posterUrl}`;
  }
  return posterUrl;
}

export function formatRuntime(minutes?: number | null): string {
  if (!minutes || minutes <= 0) return "Runtime N/A";
  const h = Math.floor(minutes / 60);
  const m = Math.round(minutes % 60);
  if (h === 0) return `${m}m`;
  return m === 0 ? `${h}h` : `${h}h ${m}m`;
}

export function formatRating(rating?: number | null): string {
  if (typeof rating !== "number" || !Number.isFinite(rating) || rating <= 0) {
    return "N/A";
  }
  return rating.toFixed(1);
}

export function formatVoteCount(count?: number | null): string {
  if (typeof count !== "number" || !Number.isFinite(count) || count <= 0) {
    return "No votes";
  }
  if (count >= 1000) {
    return `${(count / 1000).toFixed(1)}k votes`;
  }
  return `${Math.round(count)} votes`;
}

export function formatCertification(movie: Movie): string | null {
  const pick = (val: string[] | string | null | undefined): string | null => {
    if (!val) return null;
    if (Array.isArray(val)) return val[0] ?? null;
    if (typeof val === "string") {
      const cleaned = val.replace(/[[\]"]/g, "").trim();
      return cleaned || null;
    }
    return null;
  };
  return pick(movie.certification_in) ?? pick(movie.certification_us);
}

const LANG_NAMES: Record<string, string> = {
  en: "English",
  hi: "Hindi",
  ja: "Japanese",
  ta: "Tamil",
  te: "Telugu",
  fr: "French",
  es: "Spanish",
  ko: "Korean",
  de: "German",
  zh: "Chinese",
};

export function formatLanguage(code?: string | null): string {
  if (!code) return "Unknown";
  return LANG_NAMES[code.toLowerCase()] ?? code.toUpperCase();
}
