# Never Watch Movie — Frontend (Stage 7)

Interactive AI-powered movie discovery and explainable Cytoscape.js Movie Universe frontend built with React, TypeScript, and Vite.

## Visual & Functional Architecture

- **Dark Nebula Design System**: Deep obsidian-purple cosmic aesthetic with interactive `BubbleField` canvas typography, orbiting cosmic rings, and a pointer-following `CosmicLogo`.
- **Glass Search & Questionnaire Composer**: Frosted glass search bar with animated typing prompts, debounced search, and keyboard navigation (`ArrowUp`, `ArrowDown`, `Enter`, `Escape`), plus an 8-category optional AI preference questionnaire.
- **Cosmic Particle & Telemetry Visualizations**: Interactive 3D stippled particle sphere (`CosmicParticleOrb`) and segmented SVG similarity breakdown rings (`ScoreRing` + `ExplanationPanel`).
- **Movie Universe Graph (`/universe`)**: Powered by Cytoscape.js with multi-level initial neighborhoods, lazy poster loading, single-click movie details, double-click & accessible button expansion (bounded at 100 visible nodes), edge similarity explanations, and zoom/fit/reset/fullscreen controls.

## Prerequisites

- Node.js 20+ and npm 10+
- Optional for Live Mode: FastAPI backend running on `http://127.0.0.1:8001`

## Setup & Scripts

```bash
cd frontend
cp .env.example .env
npm install
npm run dev
```

Frontend dev server runs at `http://127.0.0.1:5173`.

### Available Commands

| Command | Purpose |
|---|---|
| `npm run dev` | Start Vite dev server on `http://127.0.0.1:5173` |
| `npm run typecheck` | Run TypeScript compiler check (`tsc --noEmit`) |
| `npm test` | Run Vitest unit & component test suite |
| `npm run build` | Typecheck and build production bundle to `frontend/dist` |
| `npm run preview` | Preview production build locally |

## Switching Between Mock & Live API

The UI uses a common `MovieApiService` interface (`src/services/movieApi.ts`):

- **Mock Mode (Default)**: Uses reviewed Stage 5/7 fixtures (`src/mocks/fixtures.ts`) matching the FastAPI V2 schemas so all pages and Cytoscape graph expansion work immediately offline.
- **Live Mode**: Set `VITE_API_MODE=live` in `frontend/.env` or click the **Mock Data / Live API** toggle in the top navbar (or configure the base URL under `/about#api`).

### Expected FastAPI Endpoints (`http://127.0.0.1:8001`)

- `GET /health`
- `GET /movies/search?q=...&limit=...`
- `GET /movies/{movie_id}`
- `GET /recommend/popular?limit=...`
- `GET /recommend/genre?genre=...&limit=...`
- `GET /recommend/similar/{movie_id}?limit=...`
- `POST /recommend/questionnaire`
- `GET /graph/{movie_id}`
- `POST /graph/expand/{movie_id}`
- `GET /graph/explain?source_id=...&target_id=...`
