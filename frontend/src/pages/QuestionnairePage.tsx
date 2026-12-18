import React from "react";
import { useLocation, useNavigate } from "react-router-dom";
import {
  ArrowLeft,
  ArrowRight,
  Check,
  Film,
  Loader2,
  RotateCcw,
  SkipForward,
  Sparkles,
  X,
} from "lucide-react";
import { GlassSearchBar } from "../components/GlassSearchBar";
import { ErrorState } from "../components/StateFeedback";
import { useMovieApi } from "../context/ApiModeContext";
import { CATALOG_GENRES, CATALOG_LANGUAGES, CATALOG_MOODS } from "../mocks/fixtures";
import type { Movie, QuestionnaireRequest } from "../types/movie";

export interface QuestionnaireDraft {
  genres: string[];
  moods: string[];
  storyline: string;
  minRuntime: number | null;
  maxRuntime: number | null;
  minYear: number | null;
  maxYear: number | null;
  languages: string[];
  minRating: number | null;
  favoriteMovie: Movie | null;
  limit: number;
}

const DEFAULT_DRAFT: QuestionnaireDraft = {
  genres: [],
  moods: [],
  storyline: "",
  minRuntime: null,
  maxRuntime: null,
  minYear: null,
  maxYear: null,
  languages: [],
  minRating: null,
  favoriteMovie: null,
  limit: 10,
};

const STEPS = [
  { id: "genres", title: "Preferred Genres", subtitle: "Select one or more genres you're in the mood for." },
  { id: "moods", title: "Preferred Mood", subtitle: "Pick the emotional tone you want tonight." },
  { id: "storyline", title: "Storyline Preferences", subtitle: "Describe themes, settings, or plot ideas in plain words." },
  { id: "duration", title: "Movie Duration", subtitle: "Choose a runtime window or leave open for any length." },
  { id: "years", title: "Release-Year Preferences", subtitle: "Pick a cinema era or set custom release years." },
  { id: "languages", title: "Preferred Languages", subtitle: "Filter by original audio language or explore globally." },
  { id: "rating", title: "Minimum Rating", subtitle: "Set a minimum audience score threshold." },
  { id: "favorite", title: "Favorite Movie Anchor", subtitle: "Pick a film you love so we can match its DNA." },
  { id: "review", title: "Review & Launch AI Match", subtitle: "Inspect your active preferences before submitting." },
] as const;

const DURATION_PRESETS = [
  { label: "Any Length", min: null, max: null, hint: "No runtime filter" },
  { label: "Quick Watch", min: null, max: 95, hint: "Up to 95 min" },
  { label: "Feature Standard", min: 90, max: 125, hint: "90 – 125 min" },
  { label: "Epic Cut", min: 125, max: 165, hint: "125 – 165 min" },
  { label: "Marathon", min: 160, max: null, hint: "160+ min" },
];

const ERA_PRESETS = [
  { label: "Any Era", min: null, max: null, hint: "All release years" },
  { label: "Golden & Classic", min: 1920, max: 1989, hint: "Before 1990" },
  { label: "1990s Essentials", min: 1990, max: 1999, hint: "1990 – 1999" },
  { label: "2000s Icons", min: 2000, max: 2012, hint: "2000 – 2012" },
  { label: "Modern Cinema", min: 2013, max: 2026, hint: "2013 – Present" },
];

const STORY_PROMPTS = [
  "A thrilling journey across parallel dimensions or distant space",
  "Heartwarming friendship and coming-of-age adventure",
  "A high-stakes mystery with unexpected twists",
  "An uplifting underdog story about overcoming impossible odds",
];

const STORAGE_KEY = "nvm_questionnaire_draft";

export function QuestionnairePage() {
  const { api } = useMovieApi();
  const navigate = useNavigate();
  const location = useLocation();
  const locationState = location.state as
    | { draft?: QuestionnaireDraft; favoriteMovie?: Movie }
    | null;

  const [stepIndex, setStepIndex] = React.useState(0);
  const [draft, setDraft] = React.useState<QuestionnaireDraft>(() => {
    if (locationState?.draft) return locationState.draft;
    if (locationState?.favoriteMovie) {
      return { ...DEFAULT_DRAFT, favoriteMovie: locationState.favoriteMovie };
    }
    try {
      const saved = window.sessionStorage.getItem(STORAGE_KEY);
      if (saved) return { ...DEFAULT_DRAFT, ...(JSON.parse(saved) as Partial<QuestionnaireDraft>) };
    } catch {
      // ignore storage errors
    }
    return DEFAULT_DRAFT;
  });

  const [submitting, setSubmitting] = React.useState(false);
  const [error, setError] = React.useState<string | null>(null);

  React.useEffect(() => {
    try {
      window.sessionStorage.setItem(STORAGE_KEY, JSON.stringify(draft));
    } catch {
      // ignore
    }
  }, [draft]);

  const currentStep = STEPS[stepIndex];
  const progressPct = Math.round(((stepIndex + 1) / STEPS.length) * 100);

  const toggleItem = (key: "genres" | "moods" | "languages", value: string) => {
    setDraft((prev) => {
      const list = prev[key];
      return {
        ...prev,
        [key]: list.includes(value) ? list.filter((v) => v !== value) : [...list, value],
      };
    });
  };

  const clearCurrentStep = () => {
    setDraft((prev) => {
      switch (currentStep.id) {
        case "genres":
          return { ...prev, genres: [] };
        case "moods":
          return { ...prev, moods: [] };
        case "storyline":
          return { ...prev, storyline: "" };
        case "duration":
          return { ...prev, minRuntime: null, maxRuntime: null };
        case "years":
          return { ...prev, minYear: null, maxYear: null };
        case "languages":
          return { ...prev, languages: [] };
        case "rating":
          return { ...prev, minRating: null };
        case "favorite":
          return { ...prev, favoriteMovie: null };
        default:
          return prev;
      }
    });
  };

  const handleSkip = () => {
    clearCurrentStep();
    if (stepIndex < STEPS.length - 1) setStepIndex((i) => i + 1);
  };

  const handleSubmit = async () => {
    setError(null);
    if (
      draft.minRuntime !== null &&
      draft.maxRuntime !== null &&
      draft.minRuntime > draft.maxRuntime
    ) {
      setError("Minimum runtime cannot exceed maximum runtime.");
      return;
    }
    if (draft.minYear !== null && draft.maxYear !== null && draft.minYear > draft.maxYear) {
      setError("Minimum release year cannot exceed maximum release year.");
      return;
    }

    const payload: QuestionnaireRequest = {
      genres: draft.genres,
      moods: draft.moods,
      storyline: draft.storyline.trim() ? draft.storyline.trim() : null,
      languages: draft.languages,
      min_runtime: draft.minRuntime,
      max_runtime: draft.maxRuntime,
      min_year: draft.minYear,
      max_year: draft.maxYear,
      min_rating: draft.minRating,
      favorite_movie_id: draft.favoriteMovie?.movie_id ?? null,
      limit: draft.limit,
    };

    setSubmitting(true);
    try {
      const response = await api.submitQuestionnaire(payload);
      window.sessionStorage.setItem(
        "nvm_last_recommendations",
        JSON.stringify({ draft, response })
      );
      navigate("/recommendations", { state: { draft, response } });
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Failed to compute AI recommendations."
      );
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="nvm-container nvm-section nvm-fade-up" style={{ maxWidth: 960 }}>
      <div style={{ marginBottom: 24 }}>
        <span className="nvm-kicker" style={{ marginBottom: 10 }}>
          <span className="nvm-kicker-dot" />
          Phase 1 · Find My Movie
        </span>
        <div
          style={{
            display: "flex",
            flexWrap: "wrap",
            alignItems: "flex-end",
            justifyContent: "space-between",
            gap: 14,
          }}
        >
          <div>
            <h1 className="nvm-h2">AI Discovery Questionnaire</h1>
            <p className="nvm-lede" style={{ marginTop: 6, marginBottom: 0 }}>
              Step {stepIndex + 1} of {STEPS.length}: {currentStep.title}. All steps are optional—skip
              any category or jump straight to review.
            </p>
          </div>
          <button
            type="button"
            className="nvm-btn-ghost"
            onClick={() => {
              setDraft(DEFAULT_DRAFT);
              setStepIndex(0);
              setError(null);
            }}
            style={{ display: "inline-flex", alignItems: "center", gap: 6, fontSize: 12 }}
          >
            <RotateCcw size={13} /> Reset All
          </button>
        </div>
      </div>

      {/* Step progress rail */}
      <div style={{ marginBottom: 22 }}>
        <div
          style={{
            height: 6,
            borderRadius: 99,
            background: "rgba(255,255,255,0.08)",
            overflow: "hidden",
            marginBottom: 12,
          }}
          role="progressbar"
          aria-valuemin={0}
          aria-valuemax={100}
          aria-valuenow={progressPct}
          aria-label="Questionnaire progress"
        >
          <div
            style={{
              width: `${progressPct}%`,
              height: "100%",
              background: "linear-gradient(90deg, #7b4dff, #ff4fd2)",
              transition: "width 0.35s ease",
            }}
          />
        </div>
        <div style={{ display: "flex", flexWrap: "wrap", gap: 6 }}>
          {STEPS.map((s, idx) => (
            <button
              key={s.id}
              type="button"
              onClick={() => setStepIndex(idx)}
              className="nvm-chip"
              aria-pressed={idx === stepIndex}
              style={{ padding: "5px 10px", fontSize: 10.5 }}
            >
              {idx + 1}. {s.title.split(" ")[0]}
            </button>
          ))}
        </div>
      </div>

      {/* Main Glass Questionnaire Composer Card */}
      <section className="nvm-glass" style={{ padding: "clamp(20px, 3.5vw, 34px)" }}>
        <div style={{ marginBottom: 22 }}>
          <span className="nvm-mono" style={{ color: "var(--nvm-cyan)" }}>
            Category 0{stepIndex + 1}
          </span>
          <h2 className="nvm-h3" style={{ fontSize: 24, marginTop: 4 }}>
            {currentStep.title}
          </h2>
          <p style={{ color: "var(--nvm-muted)", fontSize: 14, marginTop: 4 }}>
            {currentStep.subtitle}
          </p>
        </div>

        {/* Step 1: Genres */}
        {currentStep.id === "genres" && (
          <div style={{ display: "flex", flexWrap: "wrap", gap: 10 }}>
            {CATALOG_GENRES.map((genre) => (
              <button
                key={genre}
                type="button"
                className="nvm-chip"
                aria-pressed={draft.genres.includes(genre)}
                onClick={() => toggleItem("genres", genre)}
              >
                {draft.genres.includes(genre) && <Check size={13} />}
                {genre}
              </button>
            ))}
          </div>
        )}

        {/* Step 2: Moods */}
        {currentStep.id === "moods" && (
          <div
            style={{
              display: "grid",
              gridTemplateColumns: "repeat(auto-fill, minmax(190px, 1fr))",
              gap: 12,
            }}
          >
            {CATALOG_MOODS.map((mood) => {
              const active = draft.moods.includes(mood);
              return (
                <button
                  key={mood}
                  type="button"
                  role="checkbox"
                  aria-checked={active}
                  onClick={() => toggleItem("moods", mood)}
                  style={{
                    padding: "16px 16px",
                    borderRadius: 16,
                    textAlign: "left",
                    border: active
                      ? "1.5px solid var(--nvm-magenta)"
                      : "1px solid var(--nvm-line)",
                    background: active
                      ? "rgba(192, 77, 255, 0.2)"
                      : "rgba(255, 255, 255, 0.035)",
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "space-between",
                    gap: 10,
                    transition: "all 0.2s",
                  }}
                >
                  <span style={{ fontWeight: 700, fontSize: 15 }}>{mood}</span>
                  {active && <Check size={16} style={{ color: "var(--nvm-magenta)" }} />}
                </button>
              );
            })}
          </div>
        )}

        {/* Step 3: Storyline */}
        {currentStep.id === "storyline" && (
          <div style={{ display: "grid", gap: 14 }}>
            <textarea
              value={draft.storyline}
              maxLength={1000}
              rows={4}
              placeholder="e.g., A scientist racing against time across space to reunite with family..."
              aria-label="Storyline preferences"
              onChange={(e) => setDraft((p) => ({ ...p, storyline: e.target.value }))}
              style={{
                width: "100%",
                padding: 16,
                borderRadius: 16,
                background: "rgba(6, 7, 24, 0.65)",
                border: "1px solid var(--nvm-line-strong)",
                color: "var(--nvm-ink)",
                resize: "vertical",
                lineHeight: 1.55,
              }}
            />
            <div
              style={{
                display: "flex",
                justifyContent: "space-between",
                alignItems: "center",
                flexWrap: "wrap",
                gap: 8,
              }}
            >
              <span className="nvm-mono" style={{ color: "var(--nvm-muted)" }}>
                {draft.storyline.length} / 1000 chars
              </span>
              <div style={{ display: "flex", flexWrap: "wrap", gap: 8 }}>
                {STORY_PROMPTS.map((sample) => (
                  <button
                    key={sample}
                    type="button"
                    className="nvm-btn-ghost"
                    style={{ fontSize: 12, padding: "6px 10px" }}
                    onClick={() => setDraft((p) => ({ ...p, storyline: sample }))}
                  >
                    + {sample.slice(0, 34)}...
                  </button>
                ))}
              </div>
            </div>
          </div>
        )}

        {/* Step 4: Duration */}
        {currentStep.id === "duration" && (
          <div style={{ display: "grid", gap: 18 }}>
            <div
              style={{
                display: "grid",
                gridTemplateColumns: "repeat(auto-fit, minmax(160px, 1fr))",
                gap: 10,
              }}
            >
              {DURATION_PRESETS.map((preset) => {
                const active =
                  draft.minRuntime === preset.min && draft.maxRuntime === preset.max;
                return (
                  <button
                    key={preset.label}
                    type="button"
                    aria-pressed={active}
                    onClick={() =>
                      setDraft((p) => ({
                        ...p,
                        minRuntime: preset.min,
                        maxRuntime: preset.max,
                      }))
                    }
                    style={{
                      padding: 14,
                      borderRadius: 14,
                      textAlign: "left",
                      border: active
                        ? "1.5px solid var(--nvm-accent-bright)"
                        : "1px solid var(--nvm-line)",
                      background: active
                        ? "rgba(123, 77, 255, 0.22)"
                        : "rgba(255, 255, 255, 0.03)",
                    }}
                  >
                    <div style={{ fontWeight: 700, fontSize: 14 }}>{preset.label}</div>
                    <div className="nvm-mono" style={{ color: "var(--nvm-muted)", marginTop: 4 }}>
                      {preset.hint}
                    </div>
                  </button>
                );
              })}
            </div>

            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 12 }}>
              <label style={{ display: "grid", gap: 6, fontSize: 13, color: "var(--nvm-soft)" }}>
                Custom Min Minutes
                <input
                  type="number"
                  min={0}
                  max={400}
                  placeholder="e.g. 80"
                  value={draft.minRuntime ?? ""}
                  onChange={(e) =>
                    setDraft((p) => ({
                      ...p,
                      minRuntime: e.target.value ? Number(e.target.value) : null,
                    }))
                  }
                  style={{
                    height: 42,
                    padding: "0 12px",
                    borderRadius: 12,
                    background: "rgba(6, 7, 24, 0.65)",
                    border: "1px solid var(--nvm-line-strong)",
                  }}
                />
              </label>
              <label style={{ display: "grid", gap: 6, fontSize: 13, color: "var(--nvm-soft)" }}>
                Custom Max Minutes
                <input
                  type="number"
                  min={0}
                  max={400}
                  placeholder="e.g. 150"
                  value={draft.maxRuntime ?? ""}
                  onChange={(e) =>
                    setDraft((p) => ({
                      ...p,
                      maxRuntime: e.target.value ? Number(e.target.value) : null,
                    }))
                  }
                  style={{
                    height: 42,
                    padding: "0 12px",
                    borderRadius: 12,
                    background: "rgba(6, 7, 24, 0.65)",
                    border: "1px solid var(--nvm-line-strong)",
                  }}
                />
              </label>
            </div>
          </div>
        )}

        {/* Step 5: Release Years */}
        {currentStep.id === "years" && (
          <div style={{ display: "grid", gap: 18 }}>
            <div
              style={{
                display: "grid",
                gridTemplateColumns: "repeat(auto-fit, minmax(160px, 1fr))",
                gap: 10,
              }}
            >
              {ERA_PRESETS.map((era) => {
                const active = draft.minYear === era.min && draft.maxYear === era.max;
                return (
                  <button
                    key={era.label}
                    type="button"
                    aria-pressed={active}
                    onClick={() =>
                      setDraft((p) => ({ ...p, minYear: era.min, maxYear: era.max }))
                    }
                    style={{
                      padding: 14,
                      borderRadius: 14,
                      textAlign: "left",
                      border: active
                        ? "1.5px solid var(--nvm-accent-bright)"
                        : "1px solid var(--nvm-line)",
                      background: active
                        ? "rgba(123, 77, 255, 0.22)"
                        : "rgba(255, 255, 255, 0.03)",
                    }}
                  >
                    <div style={{ fontWeight: 700, fontSize: 14 }}>{era.label}</div>
                    <div className="nvm-mono" style={{ color: "var(--nvm-muted)", marginTop: 4 }}>
                      {era.hint}
                    </div>
                  </button>
                );
              })}
            </div>

            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 12 }}>
              <label style={{ display: "grid", gap: 6, fontSize: 13, color: "var(--nvm-soft)" }}>
                From Year
                <input
                  type="number"
                  min={1900}
                  max={2030}
                  placeholder="e.g. 1995"
                  value={draft.minYear ?? ""}
                  onChange={(e) =>
                    setDraft((p) => ({
                      ...p,
                      minYear: e.target.value ? Number(e.target.value) : null,
                    }))
                  }
                  style={{
                    height: 42,
                    padding: "0 12px",
                    borderRadius: 12,
                    background: "rgba(6, 7, 24, 0.65)",
                    border: "1px solid var(--nvm-line-strong)",
                  }}
                />
              </label>
              <label style={{ display: "grid", gap: 6, fontSize: 13, color: "var(--nvm-soft)" }}>
                To Year
                <input
                  type="number"
                  min={1900}
                  max={2030}
                  placeholder="e.g. 2024"
                  value={draft.maxYear ?? ""}
                  onChange={(e) =>
                    setDraft((p) => ({
                      ...p,
                      maxYear: e.target.value ? Number(e.target.value) : null,
                    }))
                  }
                  style={{
                    height: 42,
                    padding: "0 12px",
                    borderRadius: 12,
                    background: "rgba(6, 7, 24, 0.65)",
                    border: "1px solid var(--nvm-line-strong)",
                  }}
                />
              </label>
            </div>
          </div>
        )}

        {/* Step 6: Languages */}
        {currentStep.id === "languages" && (
          <div style={{ display: "flex", flexWrap: "wrap", gap: 10 }}>
            {CATALOG_LANGUAGES.map((lang) => (
              <button
                key={lang.code}
                type="button"
                className="nvm-chip"
                aria-pressed={draft.languages.includes(lang.code)}
                onClick={() => toggleItem("languages", lang.code)}
              >
                {draft.languages.includes(lang.code) && <Check size={13} />}
                {lang.label} ({lang.code.toUpperCase()})
              </button>
            ))}
          </div>
        )}

        {/* Step 7: Minimum Rating */}
        {currentStep.id === "rating" && (
          <div style={{ display: "grid", gap: 16 }}>
            <div style={{ display: "flex", flexWrap: "wrap", gap: 10 }}>
              {[
                { label: "Any Rating", val: null },
                { label: "6.0+ Good", val: 6.0 },
                { label: "7.0+ Great", val: 7.0 },
                { label: "7.5+ Acclaimed", val: 7.5 },
                { label: "8.0+ Masterpiece", val: 8.0 },
              ].map((opt) => (
                <button
                  key={opt.label}
                  type="button"
                  className="nvm-chip"
                  aria-pressed={draft.minRating === opt.val}
                  onClick={() => setDraft((p) => ({ ...p, minRating: opt.val }))}
                >
                  {opt.label}
                </button>
              ))}
            </div>
            <label style={{ display: "grid", gap: 8, fontSize: 13, color: "var(--nvm-soft)" }}>
              Custom Minimum Rating: {draft.minRating !== null ? `${draft.minRating.toFixed(1)} / 10` : "No minimum"}
              <input
                type="range"
                min={0}
                max={9}
                step={0.5}
                value={draft.minRating ?? 0}
                onChange={(e) => {
                  const v = Number(e.target.value);
                  setDraft((p) => ({ ...p, minRating: v === 0 ? null : v }));
                }}
                style={{ accentColor: "#a855f7", width: "100%" }}
              />
            </label>
          </div>
        )}

        {/* Step 8: Favorite Movie */}
        {currentStep.id === "favorite" && (
          <div style={{ display: "grid", gap: 16 }}>
            <GlassSearchBar
              compact
              placeholder="Search your favorite movie (e.g., Spider-Man, Finding Nemo)..."
              onSelectMovie={(movie) =>
                setDraft((p) => ({ ...p, favoriteMovie: movie }))
              }
              onSubmitSearch={(q) => {
                // In-step search helper keeps user inside questionnaire
                api.searchMovies(q, 1).then((res) => {
                  if (res.results[0]) {
                    setDraft((p) => ({ ...p, favoriteMovie: res.results[0] }));
                  }
                });
              }}
            />

            {draft.favoriteMovie ? (
              <div
                style={{
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "space-between",
                  gap: 14,
                  padding: 14,
                  borderRadius: 16,
                  background: "rgba(123, 77, 255, 0.16)",
                  border: "1px solid var(--nvm-line-strong)",
                }}
              >
                <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
                  <Film size={20} style={{ color: "var(--nvm-cyan)" }} />
                  <div>
                    <div style={{ fontWeight: 700 }}>{draft.favoriteMovie.title}</div>
                    <div className="nvm-mono" style={{ color: "var(--nvm-muted)" }}>
                      {draft.favoriteMovie.release_year ?? "N/A"} ·{" "}
                      {draft.favoriteMovie.genres.join(", ")}
                    </div>
                  </div>
                </div>
                <button
                  type="button"
                  className="nvm-btn-ghost"
                  aria-label="Remove favorite movie"
                  onClick={() => setDraft((p) => ({ ...p, favoriteMovie: null }))}
                >
                  <X size={16} />
                </button>
              </div>
            ) : (
              <p style={{ fontSize: 13.5, color: "var(--nvm-muted)", margin: 0 }}>
                Optional: selecting an anchor movie blends its plot, genre, cast, and director
                profile into your recommendations.
              </p>
            )}
          </div>
        )}

        {/* Step 9: Review */}
        {currentStep.id === "review" && (
          <div style={{ display: "grid", gap: 14 }}>
            <div
              style={{
                display: "grid",
                gridTemplateColumns: "repeat(auto-fit, minmax(220px, 1fr))",
                gap: 12,
              }}
            >
              {[
                { label: "Genres", val: draft.genres.length ? draft.genres.join(", ") : "Any", idx: 0 },
                { label: "Moods", val: draft.moods.length ? draft.moods.join(", ") : "Any", idx: 1 },
                { label: "Storyline", val: draft.storyline.trim() || "Skipped", idx: 2 },
                {
                  label: "Runtime",
                  val:
                    draft.minRuntime || draft.maxRuntime
                      ? `${draft.minRuntime ?? 0} – ${draft.maxRuntime ?? "∞"} min`
                      : "Any length",
                  idx: 3,
                },
                {
                  label: "Release Years",
                  val:
                    draft.minYear || draft.maxYear
                      ? `${draft.minYear ?? "Any"} – ${draft.maxYear ?? "Present"}`
                      : "Any era",
                  idx: 4,
                },
                {
                  label: "Languages",
                  val: draft.languages.length
                    ? draft.languages.map((l) => l.toUpperCase()).join(", ")
                    : "All languages",
                  idx: 5,
                },
                {
                  label: "Minimum Rating",
                  val: draft.minRating !== null ? `${draft.minRating.toFixed(1)}+` : "Any rating",
                  idx: 6,
                },
                {
                  label: "Favorite Movie",
                  val: draft.favoriteMovie ? draft.favoriteMovie.title : "None selected",
                  idx: 7,
                },
              ].map((row) => (
                <button
                  key={row.label}
                  type="button"
                  onClick={() => setStepIndex(row.idx)}
                  style={{
                    padding: 14,
                    borderRadius: 14,
                    textAlign: "left",
                    background: "rgba(255,255,255,0.04)",
                    border: "1px solid var(--nvm-line)",
                  }}
                >
                  <div className="nvm-mono" style={{ color: "var(--nvm-cyan)", fontSize: 10 }}>
                    {row.label} (edit)
                  </div>
                  <div style={{ fontWeight: 600, fontSize: 13.5, marginTop: 4 }}>{row.val}</div>
                </button>
              ))}
            </div>

            {error && <ErrorState title="Submission Error" message={error} />}
          </div>
        )}

        {/* Footer Controls */}
        <div
          style={{
            display: "flex",
            flexWrap: "wrap",
            alignItems: "center",
            justifyContent: "space-between",
            gap: 12,
            marginTop: 28,
            paddingTop: 18,
            borderTop: "1px solid rgba(166, 136, 255, 0.16)",
          }}
        >
          <button
            type="button"
            className="nvm-btn nvm-btn-outline"
            disabled={stepIndex === 0 || submitting}
            onClick={() => setStepIndex((i) => Math.max(0, i - 1))}
          >
            <ArrowLeft size={14} /> Back
          </button>

          <div style={{ display: "flex", flexWrap: "wrap", gap: 10 }}>
            {stepIndex < STEPS.length - 1 && (
              <>
                <button
                  type="button"
                  className="nvm-btn-ghost"
                  onClick={handleSkip}
                  style={{ display: "inline-flex", alignItems: "center", gap: 6, fontSize: 13 }}
                >
                  <SkipForward size={14} /> Skip
                </button>
                <button
                  type="button"
                  className="nvm-btn nvm-btn-primary"
                  onClick={() => setStepIndex((i) => Math.min(STEPS.length - 1, i + 1))}
                >
                  Next <ArrowRight size={14} />
                </button>
              </>
            )}

            {stepIndex === STEPS.length - 1 && (
              <button
                type="button"
                className="nvm-btn nvm-btn-primary"
                disabled={submitting}
                onClick={handleSubmit}
              >
                {submitting ? (
                  <>
                    <Loader2 size={15} style={{ animation: "nvm-spin 0.9s linear infinite" }} />
                    Calculating Matches...
                  </>
                ) : (
                  <>
                    <Sparkles size={15} />
                    Get Recommendations
                  </>
                )}
              </button>
            )}
          </div>
        </div>
      </section>
    </div>
  );
}
