<div align="center">

# 🎬 Never Watch Movie

**One movie. Endless connections.**

An explainable, full-stack movie recommendation and discovery system that combines semantic machine learning, collaborative filtering, preference-based recommendations, interactive graph exploration and conversational discovery with Nebula AI.

![React](https://img.shields.io/badge/React-18-61DAFB?logo=react&logoColor=white)
![TypeScript](https://img.shields.io/badge/TypeScript-5-3178C6?logo=typescript&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-API-009688?logo=fastapi&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![Cytoscape.js](https://img.shields.io/badge/Cytoscape.js-Graph-6D28D9)
![ONNX Runtime](https://img.shields.io/badge/ONNX_Runtime-Quantized_MiniLM-6D28D9)
![Docker](https://img.shields.io/badge/Docker-Production-2496ED?logo=docker&logoColor=white)
![Railway](https://img.shields.io/badge/Railway-Deployed-13111C?logo=railway)

**Website Link:** [**Launch the Live Application**](https://never-watch-movie-production.up.railway.app/)

[Features](#key-features) · [Architecture](#system-architecture) · [Nebula AI](#nebula-ai) · [Recommendation engine](#recommendation-engine) · [Evaluation](#evaluation-and-validation) · [Getting started](#getting-started) · [API](#api-reference)

</div>

---

## Application showcase

### 1. Landing page

![Never Watch Movie landing page showing title search, the animated Movie Universe and discovery navigation](docs/screenshots/home.webp)

*Start with a movie title, a preference questionnaire, a graph seed or Nebula AI.*

### 2. Explore movies

![Explore page with movie posters, ratings and selectable genre filters](docs/screenshots/explore.webp)

*Browse popular titles and discover movies through genre filters.*

### 3. AI discovery questionnaire

![Nine-step preference questionnaire displaying genre selection](docs/screenshots/questionnaire.webp)

*Choose from eight optional preference categories, then review and submit.*

### 4. Ranked movie recommendations

![Ranked movie matches with scores, preference relevance and graph navigation](docs/screenshots/recommendations.webp)

*Inspect ranked matches, preference scores and score breakdowns, or enter the Movie Universe.*

### 5. Movie Universe Explorer

![Interactive Finding Nemo movie graph with poster nodes, connections and a movie inspector](docs/screenshots/movie-universe.webp)

*Explore related movie nodes, expand branches and inspect movie details and connections.*

### 6. Nebula AI

![Nebula AI conversational discovery displaying ranked results for a movie request](docs/screenshots/nebula-ai.webp)

*Describe a movie in natural language, refine preferences, compare movies or request a grounded explanation.*

## Contents

- [Application showcase](#application-showcase) · [Overview](#overview) · [Project at a glance](#project-at-a-glance) · [Key features](#key-features)
- [System architecture](#system-architecture) · [Production deployment](#production-deployment) · [Technology stack](#technology-stack) · [Data and preprocessing](#data-and-preprocessing)
- [Recommendation engine](#recommendation-engine) · [Movie Universe](#movie-universe) · [Nebula AI](#nebula-ai)
- [Evaluation and validation](#evaluation-and-validation) · [Project structure](#project-structure)
- [Getting started](#getting-started) · [First-run verification](#first-run-verification) · [Example user journeys](#example-user-journeys)
- [API reference](#api-reference) · [Running tests](#running-tests) · [Troubleshooting](#troubleshooting)
- [Limitations and future work](#limitations-and-future-work) · [Contributing](#contributing) · [Data attribution](#data-attribution)

## Overview

Choosing what to watch can be difficult when a catalog offers many titles but little context about how movies are related. **Never Watch Movie** addresses this by providing three complementary discovery experiences:

- **Find My Movie:** A guided questionnaire with eight optional preference categories and a review step that recommends movies based on a viewer's preferences, without requiring an existing rating history.
- **Movie Universe:** An interactive, multi-level graph that lets users navigate from one movie to related movies, expand branches and inspect the factors behind each connection.

- **Nebula AI:** Natural-language movie discovery, preference refinement, similar-title searches, comparisons and contextual explanations grounded in catalog results.

The application is a discovery and recommendation tool, not a streaming service. Its distinguishing feature is explainability: a user can inspect how plot, genre, keywords, director, cast and collection information contribute to a relationship.

## Project at a glance

| Metric | V2 snapshot |
|:--|--:|
| Total stored movie records | 7,219 |
| Internally indexed movie records | 7,219 |
| Validated Indian-region recommendation / graph candidates | 2,825 |
| Legacy MovieLens mappings | 4,976 |
| Historical users | 610 |
| Total retained ratings | 94,635 |
| Training ratings | 76,229 |
| Validation ratings | 9,203 |
| Test ratings | 9,203 |
| Movie plot embeddings | 7,219 × 384 |
| Movies with training ratings | 4,930 |
| Movies without training ratings | 2,289 |
| Maximum visible graph nodes | 100 |
| Future stored catalog target | 10,000 |
| Nebula AI local Ollama functional checks | 27/27 passed |

> These figures come from the project's local V2 preprocessing and smoke-test reports. The full internal catalog is retained, while public-facing search, recommendations and graphs apply the project's regional suitability policy. Indexed records are not equivalent to user-visible candidates.

## Key features

| Feature | Description |
|:--|:--|
| Movie search | Exact, partial and fuzzy title matching with exact-match priority. |
| Movie details | Posters, overview, ratings, genres, runtime, cast and directors. |
| Genre discovery | Browse recommendations based on selected genres. |
| Cold-start questionnaire | Eight optional preference categories with explained recommendations. |
| Content-based filtering | Compare plot text, genre, keywords, director and cast. |
| Semantic similarity | Sentence-transformer embeddings capture plot meaning beyond exact keywords. |
| Collaborative filtering | Item-based similarity learned from historical MovieLens ratings. |
| Hybrid recommendations | Blend semantic user profiles with collaborative signals. |
| Movie Universe | Explore an interactive multi-level movie relationship graph. |
| Graph controls | Expand branches, inspect nodes and edges, zoom, pan, fit, reset and fullscreen. |
| Explainability | Display feature similarity, effective weights and score contributions. |
| Responsive UI | Dark Nebula visual theme, animated genre marquee, glass components and mobile navigation. |
| Nebula AI | Production semantic genre/mood inference, temporary search context and grounded follow-up explanations; optional local Qwen3 assistance. |
| Response optimization | Bounded embedding caches, timed requests and CPU-optimized ONNX inference. |
| Live API integration | FastAPI supplies real results; mock fixtures are restricted to automated testing. |

Personalized recommendations use historical dataset user IDs for experimentation. User accounts, authentication and persistent application-level watch histories are not implemented.

## System architecture

### Source-code architecture

[![Source-code architecture showing frontend, FastAPI routers, recommendation engine, movie graph, Nebula AI and persistent data](docs/architecture/system-architecture.png)](docs/architecture/system-architecture.png)

*Click the diagram to view the full-resolution image. The file-level graph follows the actual runtime modules, not unused scaffolding.*

[Editable Mermaid source](docs/architecture/system-architecture.mmd) · [Graphviz source](docs/architecture/system-architecture.dot)

### Production deployment architecture

[![Railway deployment architecture from GitHub and Docker build through Uvicorn, the frontend and persistent volume](docs/architecture/deployment-architecture.png)](docs/architecture/deployment-architecture.png)

[Editable Mermaid source](docs/architecture/deployment-architecture.mmd) · [Graphviz source](docs/architecture/deployment-architecture.dot)

The production Docker image builds the React frontend with Node.js 22, then serves the compiled application and FastAPI REST endpoints from a Python 3.12 runtime. The application initializes the V2 recommendation engine and graph service at startup. The matching V2 artifacts are supplied via persistent storage rather than bundled into Git.

## Production deployment

| Component | Configuration |
|:--|:--|
| Live application | [never-watch-movie-production.up.railway.app](https://never-watch-movie-production.up.railway.app/) |
| Hosting | Railway |
| Build | Multi-stage `Dockerfile.deploy` |
| Runtime | Python 3.12, Uvicorn single worker |
| Frontend | Compiled React application, same-origin API at `/api` |
| AI provider | `NVM_AI_PROVIDER=semantic` |
| Embedding backend | `NVM_EMBEDDING_BACKEND=onnx` |
| Model | Quantized all-MiniLM-L6-v2 (CPU) |
| Artifact directory | `/app/data/processed/v2` |
| Health check | `/health` or `/api/health` |

The repository's local deployment Compose file sets a 512 MB memory limit and one CPU; this is a configured local constraint, not a measured Railway resource requirement. Production capacity, concurrency and latency should be measured separately.

The application has been deployed to Railway; no continuous uptime or fresh cloud benchmark is claimed here.

## Technology stack

| Layer | Technologies |
|:--|:--|
| Frontend | React, TypeScript, Vite, React Router, CSS, Lucide icons |
| Graph visualization | Cytoscape.js, PyVis (offline graph demos) |
| Backend | Python, FastAPI, Uvicorn, Pydantic |
| Data processing | pandas, NumPy, SciPy |
| Machine learning | scikit-learn, TF-IDF, cosine similarity, item-based collaborative filtering |
| NLP | all-MiniLM-L6-v2, ONNX Runtime, Hugging Face Tokenizers; Sentence Transformers/PyTorch for development |
| Conversational AI | Deterministic parsing and semantic intent inference; optional local Ollama/Qwen3 4B |
| Data sources | MovieLens Latest Small, TMDB metadata |
| Experimentation | Jupyter Notebook, Matplotlib, Seaborn, NetworkX |
| Testing | unittest, HTTPX, TypeScript, Vitest, React Testing Library |
| Deployment | Docker, Docker Compose, Railway, Uvicorn |
| Version control | Git, GitHub |

## Data and preprocessing

### Data sources

- [MovieLens Latest Small](https://grouplens.org/datasets/movielens/) — historical ratings, user IDs, movie links and tags.
- [TMDB](https://www.themoviedb.org/) — descriptive movie metadata, genres, keywords, credits, certifications and image paths.

The V2 pipeline preserves the legacy MovieLens mapping while using TMDB movie identifiers as the unified catalog IDs.

### Historical interaction split

| Data split | Ratings |
|:--|--:|
| Training | 76,229 |
| Validation | 9,203 |
| Test | 9,203 |
| **Total** | **94,635** |

The historical split is preserved in V2. Validation supports model selection; held-out test data are reserved for evaluation.

### Feature engineering

- Plot overviews and sentence embeddings
- Genre, keyword, director and cast sets
- Movie collection membership
- Runtime, release year and language
- Rating, popularity and weighted quality features
- Mood and storyline-related preference signals
- Regional certifications
- Historical user-item interactions

Movie metadata, trained artifacts and ratings are intentionally excluded from version control. Refer to [dataset documentation](docs/DATASET.md) and [preprocessing documentation](docs/PREPROCESSING.md) for earlier development details.

## Recommendation engine

### 1. Content-based and semantic similarity

The engine supports four comparison methods:

| Method | Approach |
|:--|:--|
| TF-IDF | Sparse text-vector similarity |
| Weighted TF-IDF | Plot TF-IDF plus structured movie features |
| Semantic only | Plot-embedding cosine similarity |
| Semantic weighted | Plot semantics combined with structured feature similarities |

The semantic model is `sentence-transformers/all-MiniLM-L6-v2`, producing a 384-dimensional vector for each plot. Normalized vectors enable cosine similarity through a dot product.

The standard movie similarity engine combines available features using these base weights:

| Feature | Weight | Similarity measure |
|:--|--:|:--|
| Plot | 35% | Semantic or plot TF-IDF cosine similarity |
| Genre | 25% | Jaccard overlap |
| Keywords | 20% | IDF-weighted Jaccard overlap |
| Director | 10% | Shared-director indicator |
| Cast | 10% | Jaccard overlap |

Missing feature channels are excluded and the remaining weights are normalized. The weighted similarity score is the sum of normalized feature contributions.

### 2. Collaborative filtering

Historical user-item interactions are used to estimate item-based collaborative similarity. The engine identifies previously liked movies (rating at least 4), combines their collaborative signals, and excludes movies already rated by that historical user.

### 3. Hybrid personalization

The validated historical model uses 25% semantic and 75% collaborative weighting:

```text
Hybrid score = 0.25 × normalized semantic score
             + 0.75 × normalized collaborative score
```

A semantic user profile is formed from positively rated movies. The two score channels are normalized before blending, and the final candidate selection applies suitability filtering. Users with no usable rating history receive a popularity-based fallback.

### 4. Cold-start questionnaire

The questionnaire works independently of a stored user profile.

| Step | Preference |
|---:|:--|
| 1 | Preferred genres |
| 2 | Preferred mood |
| 3 | Storyline or theme |
| 4 | Runtime range |
| 5 | Release-year range |
| 6 | Languages |
| 7 | Minimum rating |
| 8 | Favorite movie anchor |

Runtime, release years, rating and language constrain the candidate pool. Available scoring channels are normalized from the following base weights:

| Scoring channel | Weight |
|:--|--:|
| Genre | 30% |
| Storyline | 25% |
| Mood | 20% |
| Quality | 15% |
| Favorite movie | 10% |

Storyline matching uses sentence embeddings; mood combines metadata signals and semantic prompts. The engine applies preference-relevance thresholds rather than padding an empty result with unrelated titles.

## Movie Universe

The Movie Universe is an interactive, explainable movie similarity network.

- **Nodes:** Movies, rendered with poster thumbnails or genre-colored fallbacks.
- **Edges:** Similarity relationships between eligible movies.
- **Seed:** The selected anchor movie.
- **Expansion:** Select or double-click a non-seed node to explore additional connections.
- **Bounded graph:** Up to 100 visible nodes, with duplicate handling and incremental insertion.
- **Inspector:** Movie metadata or a feature-level edge explanation.

### Graph-specific scoring

The graph service uses a separate V2 scoring configuration from the standard similarity engine.

| Base component | Base weight | Effective weight when all channels are available |
|:--|--:|--:|
| Plot | 25% | 20% |
| Genre | 20% | 16% |
| Keywords | 20% | 16% |
| Director | 20% | 16% |
| Cast | 15% | 12% |
| Collection | — | 20% |

```text
Graph score = 0.80 × normalized base similarity
            + 0.20 × shared-collection indicator
```

If a base feature is missing, its weight is redistributed across available base channels. The graph explanation exposes the actual per-edge effective weights and contributions. Collection membership is a separate indicator.

Graph candidates come from the previously validated graph artifacts and the engine catalog. The frontend does not invent connections or calculate replacement recommendation scores.

## Nebula AI

Nebula AI supports natural-language discovery, similar-title searches, comparisons and explanations grounded in the V2 movie catalog.

1. **Intent parsing:** Extract explicit genres, moods, languages, release years, runtime and rating preferences.
2. **Semantic inference:** Use MiniLM embeddings to infer missing genre and mood labels from supported semantic prototypes. Thresholds and ambiguity checks limit unsupported guesses; explicit preferences are preserved.
3. **Production ONNX encoder:** Quantized MiniLM runs through ONNX Runtime on CPU. Model and tokenizer artifacts are downloaded during Docker build and used from the offline cache at runtime.
4. **Grounded recommendations:** The shared engine ranks catalog entries, applies regional eligibility and returns real scores and metadata. It does not generate arbitrary movie titles.
5. **Context and explanations:** Temporary in-memory sessions support refinement and contextual explanations. Context expires after inactivity and is not durable across server restarts.

### AI provider modes

| Mode | Provider | Purpose |
|:--|:--|:--|
| Production | `semantic` | Lightweight semantic intent inference using ONNX MiniLM; no external LLM API or Ollama server needed |
| Optional local | `ollama` | Qwen3 4B Instruct assistance for development, with deterministic parsing and fallback |

The deployed conversational feature is a catalog-grounded recommendation interface, not a general-purpose generative LLM. Query embeddings are cached with bounded storage. The chatbot falls back gracefully when inference is unavailable.

### Example chat requests

- "English sci-fi movie under two hours after 2015 rated 7.5"
- "Movies like Finding Nemo"
- "Compare Finding Nemo vs Toy Story"
- "Why did you recommend this movie?"
- "Why did you not recommend Finding Nemo?"

## Evaluation and validation

The following are previously reported V1 held-out test results (559 evaluated users). They document selection of the hybrid blend; they are **not** fresh metrics for V2 or the current public candidate pool.

| Model | Precision@10 | Recall@10 | NDCG@10 | Hit Rate@10 |
|:--|--:|--:|--:|--:|
| Popularity | 0.02773 | 0.04892 | 0.04678 | 0.19499 |
| Semantic profile | 0.00447 | 0.00788 | 0.00722 | 0.04472 |
| Collaborative | **0.04025** | 0.07852 | 0.06488 | 0.27907 |
| Hybrid (0.25 semantic) | 0.04007 | **0.08109** | **0.06526** | **0.28444** |
| Hybrid (0.50 semantic) | 0.03453 | 0.05854 | 0.04854 | 0.24866 |
| Hybrid (0.75 semantic) | 0.02093 | 0.04222 | 0.03749 | 0.18068 |

The selected 0.25 blend achieved validation Precision@10 = 0.05109, Recall@10 = 0.09736, NDCG@10 = 0.08383 and Hit Rate@10 = 0.33514. Individual metrics measure different aspects of recommendation quality; none establishes human relevance or production performance by itself.

### Reported integration checks

| Check | Previously reported result |
|:--|:--|
| V2 engine smoke test | Passed with matching 7,219 indexed and 2,825 eligible records |
| V2 plot fingerprint | Matched |
| Historical personalized users checked | 20 |
| Backend live API smoke tests | 17/17 passed |
| Frontend Vitest suite | 9/9 passed |
| TypeScript and production build | Passed locally |
| Browser graph and poster verification | Manually checked |

The reported test counts are development results, not a continuously running CI badge. The V2 smoke test was rerun after restoring the validated eligibility policy (2,825 actual and expected). Fresh V2 held-out ranking evaluation and cloud load testing remain outstanding.

### Nebula AI live functional evaluation

Measured on the developer's actual V2 catalog (2,825 approved candidate IDs) and local Qwen3 model, using `scripts/evaluate_nebula.py`:

| Category | Passed |
|:--|--:|
| Preference and numerical filters | 7/7 |
| Input validation and error handling | 5/5 |
| Genre and mood inference | 6/6 |
| Catalog grounding and comparison | 3/3 |
| Conversational context | 5/5 |
| Repeated request parity and caching | 1/1 |
| **Total** | **27/27** |

The 100% is the pass rate of the defined cases, not general recommendation accuracy. The six inference cases check whether at least one expected label was inferred; they do not measure precision across all generated labels. Human relevance grading remains pending. The automated regression suite also passed 16/16 tests with simulated model outputs and a small fixture catalog; the frontend has previously passed 9/9 tests.

### Measured chatbot latency

Developer laptop: Intel Core i5-13420H, 16 GB nominal RAM, NVIDIA GeForce RTX 3050 Laptop GPU (6 GB). Qwen3 was observed fully GPU-offloaded. MiniLM query inference uses CPU.

| Scenario | Measured response time |
|:--|--:|
| First cold request | 30,932.56 ms |
| Identical repeat requests (mean of 2) | 37.05 ms |
| New requests while models warm (mean of 2) | 733.95 ms |
| Later repeat on evaluation prompt | 42.42 ms |
| Median client latency across mixed evaluation workload | 70.34 ms |

These are small local measurements, not production load-test or latency guarantees. The cold-start delay remains. The Stage 9 production image uses a different semantic/ONNX configuration; these local Ollama timings are not evidence of Railway latency.

## Project structure

```text
Never-Watch-Movie/
├── backend/
│   ├── main.py
│   ├── routers/                   # Movies, recommendations, graph, chat
│   └── tests/                     # Live API and chatbot regression tests
├── recommendation_engine/
│   ├── eligibility.py
│   ├── search_engine.py
│   ├── engine.py
│   ├── engine_v2.py
│   ├── onnx_encoder.py           # Quantized CPU inference
│   └── chatbot/                  # Parsing, semantic intent, context and explanations
├── graph_engine/                  # Reserved scaffold
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── context/
│   │   ├── mocks/                 # Automated-test fixtures
│   │   ├── pages/
│   │   ├── services/
│   │   ├── styles/
│   │   ├── test/
│   │   ├── types/
│   │   └── utils/
│   ├── package.json
│   └── vite.config.ts
├── scripts/                       # Data, artifacts, graph helpers, audits and demos
├── notebooks/                     # Research and experimentation
├── tests/                         # Engine regression tests
├── docs/
├── data/                          # Local, ignored raw and processed artifacts
├── Dockerfile.deploy              # Multi-stage production build
├── compose.deploy.yml             # Local production-like deployment
├── requirements-deploy.txt        # Lightweight production dependencies
├── .env.example
├── .gitignore
├── requirements.txt
├── requirements-lock.txt
└── README.md
```

The graph router imports several files from `scripts/`, including `demo_graph.py`, `graph_expand_v2.py`, `compare_graph_weights.py`, `graph_v3.py` and `finalize_stage5.py`. These are runtime dependencies, not merely disposable demos.

## Getting started

### Prerequisites

- Python 3.12 (development environment)
- Node.js 22 and npm (matches production build)
- Git
- The validated local V2 data/model/graph artifacts and a cached semantic model
- Optional Ollama and Qwen3 4B only for the local LLM provider
- TMDB credentials only if performing authorized metadata collection

> Cloning the GitHub repository downloads the code, not the private/generated V2 artifacts. The live FastAPI backend cannot start without those files. Obtain the matching artifacts through the project maintainer or reproduce them from the project's data pipeline using the required authorized datasets. Do not commit credentials or private artifacts.

### 1. Clone the repository

```powershell
git clone https://github.com/iamabhinav27/Never-Watch-Movie.git
cd Never-Watch-Movie
```

### 2. Set up Python

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pip check
```

`requirements-lock.txt` records the original environment; verify its package versions and platform compatibility when recreating the environment or deploying. PyVis is needed for optional offline rendering and is included in the lock snapshot.

### 3. Restore the matching runtime artifacts

```text
data/processed/v2/
├── movies_cleaned.csv
├── ratings_train.csv
├── preprocessing_report.json
├── models/
│   ├── movie_index.csv
│   ├── semantic_config.json
│   ├── plot_embeddings.npy
│   ├── tfidf_matrix.npz
│   └── plot_tfidf_matrix.npz
└── graph/
    ├── neighbors_IN.json
    └── report.json
```

Additional validation/test ratings and historical artifacts are required for offline evaluation. The V2 loader checks movie IDs, row alignment, model configuration and the plot fingerprint; preserve the matching artifact set. The questionnaire's semantic encoder loads the locally cached pretrained model (no inference-time model download).

### 4. Optional: start Ollama (local AI assistance)

Install Ollama from [ollama.com](https://ollama.com/) if it is not already installed. In a new PowerShell terminal:

```powershell
ollama pull qwen3:4b-instruct-2507-q4_K_M
ollama list
ollama serve
```

If Ollama is already running in the background, skip `ollama serve`. Keep it bound to the local machine; do not expose the unauthenticated Ollama endpoint publicly. The model is approximately 2.5 GB on disk. The AI path gracefully falls back if unavailable.

### 5. Start FastAPI (development)

From the root directory, in another terminal:

```powershell
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8001
```

Wait for the application startup message. Keep this terminal running. To use semantic intent without Ollama in this development environment, set `$env:NVM_AI_PROVIDER = 'semantic'` before starting Uvicorn.

### 6. Start the React frontend

In another terminal:

```powershell
cd frontend
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
npm ci
npm run dev
```

Ensure `frontend/.env` contains:

```env
VITE_API_BASE_URL=http://127.0.0.1:8001
```

The website uses the live backend by default. Mock services are only used by automated tests; backend outages are shown as errors.

### Local URLs

| Service | URL |
|:--|:--|
| Frontend | http://127.0.0.1:5173 |
| Backend health | http://127.0.0.1:8001/health |
| Swagger API documentation | http://127.0.0.1:8001/docs |
| Movie Universe | http://127.0.0.1:5173/universe |
| Nebula AI | http://127.0.0.1:5173/chat |
| Chat health | http://127.0.0.1:8001/chat/health |

### Run the production-like Docker container

Restore the complete matching V2 artifacts under `data/processed/v2` first, then run from the repository root:

```powershell
docker compose -f compose.deploy.yml up --build
```

Open [http://127.0.0.1:8004](http://127.0.0.1:8004) and check [http://127.0.0.1:8004/health](http://127.0.0.1:8004/health).

The Compose configuration mounts local artifacts read-only. For Railway, ensure the persistent volume makes the same artifact directory available to the app, and the service uses the production Dockerfile. Never commit secrets or generated data to Git.

## First-run verification

After starting the required local services, use a separate PowerShell terminal to verify the backend before opening the frontend:

```powershell
$health = Invoke-RestMethod "http://127.0.0.1:8001/health"
$health | ConvertTo-Json -Depth 5
Invoke-RestMethod "http://127.0.0.1:8001/chat/health"
Start-Process "http://127.0.0.1:5173"
```

For the documented V2 artifact snapshot, expect a healthy backend, 7,219 indexed records, an embedding shape of 7,219 × 384, and 2,825 graph candidates. If using optional local Ollama assistance, verify its availability separately with `ollama list`. A successful health check does not prove recommendation relevance, so run the test suite separately.

## Example user journeys

| Goal | Steps | What to inspect |
|:--|:--|:--|
| Discover a familiar title | Search for Finding Nemo from Home or Explore; open its details | Title metadata and related movies |
| Get recommendations without a user history | Open Find My Movie; choose Animation and an uplifting mood; submit | Ranked results and their explanations |
| Explore relationships visually | Open Movie Universe; select Toy Story; inspect a connection and expand a non-seed node | Neighborhood changes and feature contributions |
| Refine a natural-language search | In Nebula AI, ask for animated adventures; refine with “Under two hours” in the same conversation | Preserved preferences and eligible results |
| Understand a recommendation | After receiving chat results, ask “Why this movie?” | The previous result's actual ranking factors, not a newly generated list |

The exact movies and scores depend on the catalog, selected filters and model artifacts. If a combination is too restrictive, an empty result is valid; do not weaken eligibility or numerical constraints to populate the interface.

## API reference

All paths below are relative to the API base URL. On Railway use the same-origin `/api` prefix; for direct local development legacy unprefixed endpoints are also registered.

| Method | Endpoint | Purpose |
|:--|:--|:--|
| GET | `/api` (absolute path) | Application identity |
| GET | `/health` | Engine and graph health |
| GET | `/movies/search?q=Toy%20Story&limit=10` | Title search |
| GET | `/movies/{movie_id}` | Movie metadata |
| GET | `/recommend/popular?limit=10` | Popular movies |
| GET | `/recommend/genre?genre=Animation&limit=10` | Recommendations by genre |
| GET | `/recommend/similar/{movie_id}?limit=10` | Similar movies |
| GET | `/recommend/personalized/{user_id}?limit=10` | Historical-user hybrid results |
| POST | `/recommend/questionnaire` | Preference-based recommendations |
| GET | `/graph/{movie_id}` | Initial graph snapshot |
| POST | `/graph/expand/{movie_id}` | Expand a visible branch |
| GET | `/graph/explain?source_id=...&target_id=...` | Edge contribution explanation |
| GET | `/chat/health` | Chat readiness and semantic cache statistics |
| POST | `/chat/message` | Chat discovery, refinements and explanations |

### Example: questionnaire

```json
{
  "genres": ["Animation"],
  "moods": ["Feel-good"],
  "storyline": "An uplifting adventure about friendship",
  "languages": ["en"],
  "max_runtime": 120,
  "min_rating": 7,
  "limit": 10
}
```

Send this JSON to `POST /recommend/questionnaire` using the local Swagger UI. Optional preferences may be omitted. Responses include ranked movies and available score contributions.

Graph expansion requires a seed ID and the IDs of all currently visible nodes. The frontend manages this state and enforces the visible-node limit.

### Example: Nebula AI chat

```json
{
  "message": "A journey through distant planets and mysterious civilizations",
  "limit": 5,
  "ai_assist": true,
  "follow_up": false
}
```

Send to `POST /chat/message`. The response includes `reply`, `session_id`, `results`, `ai` and `timings_ms`. Reuse the session ID for contextual questions; set `follow_up: true` for structured refinements. See [the chat API guide](docs/NEBULA_AI.md) for examples and limitations.

## Running tests

### Python regression and integration checks

From the repository root:

```powershell
python -m unittest discover -s tests -p test_integrated_engine.py -v
python scripts/check_v2_engine.py
```

The second command requires the matching V2 artifacts and cached semantic model.

With the FastAPI server running, test the HTTP endpoints separately:

```powershell
python backend/tests/test_api.py
python -m unittest backend.tests.test_chat_context backend.tests.test_chat_performance -v
python scripts/evaluate_nebula.py
```

The live evaluator writes `outputs/nebula_eval/evaluation.json` and `relevance_review.csv`. Keep generated reports local; the review sheet is intended for human relevance ratings.

### Frontend verification

```powershell
cd frontend
npm run typecheck
npm test
npm run build
```

The production frontend bundle is generated in `frontend/dist/`. It is excluded from Git.

## Troubleshooting

| Symptom | Diagnostic and resolution |
|:--|:--|
| Frontend reports that the API is unreachable | Verify `http://127.0.0.1:8001/health`; start FastAPI from the project root and wait for startup. Check `frontend/.env` and restart Vite after changes. |
| npm reports missing package.json (ENOENT) | Run npm commands inside `frontend/`, not the repository root. |
| Port 5173 is already in use | Reuse the existing frontend server or stop that terminal with Ctrl+C before restarting Vite. |
| Missing artifact or plot fingerprint mismatch | Restore the matching V2 file set and rerun `python scripts/check_v2_engine.py`. Do not bypass provenance checks or change the expected eligibility count. |
| Ollama is not recognized in PowerShell | Reopen the terminal after installation, then run `ollama --version`. If needed use the executable's installed path. |
| Optional AI inference is unavailable | Check `ollama list` and `http://127.0.0.1:11434/api/tags`; make sure the configured Qwen3 model is installed. Confirm `ai.status` in the chat response. Deterministic recommendations remain available. |
| First chat request is slower than later ones | Model loading and first semantic inference may cause cold-start latency. Compare cold and warm timings rather than treating them as the same workload. |
| A follow-up cannot find prior results | Start a new discovery request; temporary context may have expired or been lost during a backend restart. |
| Some posters are absent | Use browser developer tools to check the live response's `poster_url` and the image request. External image CORS restrictions can affect canvas rendering. Keep fallback visuals and follow provider image-use rules. |

For an Ollama installation in the usual Windows local application directory, the following can restore its command for the current PowerShell session:

```powershell
if (Test-Path "$env:LOCALAPPDATA\Programs\Ollama\ollama.exe") {
    $env:Path += ";$env:LOCALAPPDATA\Programs\Ollama"
}
ollama --version
```

## Limitations and future work

- Public recommendations depend on the validated regional candidate pool and available metadata; catalog size does not equal recommendation coverage.
- Historical ranking metrics were measured on the earlier V1 split, not the current production catalog.
- No persistent user accounts, watch-history synchronization or streaming playback are implemented.
- Nebula AI uses bounded intent inference and deterministic catalog retrieval rather than an unrestricted conversational LLM.
- Production load testing, fresh V2 ranking evaluation, human relevance review and expansion toward the 10,000-record catalog target are future work.

## Contributing

Contributions should be made through a feature branch and reviewed before merging into `main`. Include a description of behavior changes and test results. Do not commit API keys, private datasets, generated model files or local environment files.

### Project Validation

- Changes are limited to the intended feature or documentation scope.
- Backend eligibility and artifact checks passed.
- Chat regression and live API tests passed.
- Frontend type checking, tests, and production build passed.
- Screenshots and documentation accurately represent application behavior.
- API keys, private datasets, model weights, environment files, and generated outputs are excluded from version control.

## Data attribution

This project uses metadata from [TMDB](https://www.themoviedb.org/) and historical interaction data from [MovieLens](https://grouplens.org/datasets/movielens/). It is an independent educational software project, not affiliated with either provider. Review applicable usage, attribution and redistribution requirements before public deployment. No separate repository license is currently declared in the supplied source snapshot.

---

<div align="center">

**Never Watch Movie — One movie. Endless connections.**

[Live Application](https://never-watch-movie-production.up.railway.app/) · [GitHub Repository](https://github.com/iamabhinav27/Never-Watch-Movie)

</div>

