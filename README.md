<div align="center">

# 🎬 Never Watch Movie

**One movie. Endless connections.**

An explainable, full-stack movie recommendation and discovery system that combines semantic machine learning, collaborative filtering, preference-based recommendations and interactive graph exploration.

![React](https://img.shields.io/badge/React-18-61DAFB?logo=react&logoColor=white)
![TypeScript](https://img.shields.io/badge/TypeScript-5-3178C6?logo=typescript&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-API-009688?logo=fastapi&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![Cytoscape.js](https://img.shields.io/badge/Cytoscape.js-Graph-6D28D9)
![Status](https://img.shields.io/badge/Status-Stage%207%20integrated-238636)

[Features](#key-features) · [Architecture](#system-architecture) · [Recommendation engine](#recommendation-engine) · [Evaluation](#evaluation-and-validation) · [Getting started](#getting-started) · [API](#api-reference) · [Roadmap](#development-roadmap)

</div>

---

## Overview

Choosing what to watch can be difficult when a catalog offers many titles but little context about how movies are related. **Never Watch Movie** addresses this by providing two complementary discovery experiences:

- **Find My Movie:** A guided, eight-step questionnaire that recommends movies based on a viewer's preferences, without requiring an existing rating history.
- **Movie Universe:** An interactive, multi-level graph that lets users navigate from one movie to related movies, expand branches and inspect the factors behind each connection.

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
| Live API integration | FastAPI supplies real results; mock fixtures are restricted to automated testing. |

Personalized recommendations use historical dataset user IDs for experimentation. User accounts, authentication and persistent application-level watch histories are not implemented.

## System architecture

```mermaid
flowchart TD
    U["User"] --> UI["React + TypeScript frontend"]
    UI --> API["FastAPI REST API"]
    UI --> VIS["Cytoscape.js graph renderer"]
    API --> SEARCH["Search and metadata service"]
    API --> REC["Recommendation engine"]
    API --> GRAPH["Movie Universe graph service"]
    SEARCH --> POLICY["Regional suitability filtering"]
    REC --> POLICY
    GRAPH --> POLICY
    SEARCH --> DATA["V2 movie metadata and title index"]
    REC --> DATA
    REC --> MODELS["TF-IDF and 384-d plot embeddings"]
    REC --> RATINGS["MovieLens training interactions"]
    GRAPH --> MODELS
    GRAPH --> NEIGHBORS["Validated graph artifacts"]
    POLICY --> OUT["Ranked movies and explainable graph results"]
    OUT --> API
```

### Application workflow

1. Historical movie and rating data are matched with movie metadata.
2. Preprocessing normalizes identifiers, structured metadata and certifications.
3. Text and semantic features are generated; historical interaction data support collaborative scoring.
4. The backend loads the aligned V2 artifacts and constructs search and recommendation services.
5. The frontend sends a movie title or questionnaire preferences to the API.
6. The engine scores relevant, eligible candidates and returns ranked results.
7. The graph service creates and expands a bounded neighborhood, with feature-level explanations.
8. The frontend displays the results and graph without retraining models at request time.

## Technology stack

| Layer | Technologies |
|:--|:--|
| Frontend | React, TypeScript, Vite, React Router, CSS, Lucide icons |
| Graph visualization | Cytoscape.js, PyVis (offline graph demos) |
| Backend | Python, FastAPI, Uvicorn, Pydantic |
| Data processing | pandas, NumPy, SciPy |
| Machine learning | scikit-learn, TF-IDF, cosine similarity, item-based collaborative filtering |
| NLP | Sentence Transformers, all-MiniLM-L6-v2, PyTorch |
| Data sources | MovieLens Latest Small, TMDB metadata |
| Experimentation | Jupyter Notebook, Matplotlib, Seaborn, NetworkX |
| Testing | unittest, HTTPX, TypeScript, Vitest, React Testing Library |
| Version control | Git, GitHub |
| Deployment | AWS (planned, Stage 8) |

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

## Evaluation and validation

### Historical Stage 4 offline evaluation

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

The reported test counts are development results, not a continuously running CI badge. The V2 held-out evaluation, strict eligibility regression assertions and a fresh production readiness audit remain to be verified. In particular, the existing V2 smoke test should be tightened to reject a runtime eligibility count that differs from the stored validated count before deployment.

## Project structure

```text
Never-Watch-Movie/
├── backend/
│   ├── main.py
│   ├── routers/                   # Movies, recommendations and graph
│   └── tests/                     # Live API smoke test
├── recommendation_engine/
│   ├── eligibility.py
│   ├── search_engine.py
│   ├── engine.py
│   └── engine_v2.py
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
├── deployment/                    # Reserved for deployment configuration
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
- Node.js 20+ and npm
- Git
- The validated local V2 data/model/graph artifacts and a cached semantic model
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

### 4. Start FastAPI

From the root directory, in terminal 1:

```powershell
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8001
```

Wait for the application startup message. Keep this terminal running.

### 5. Start the React frontend

In terminal 2:

```powershell
cd frontend
Copy-Item .env.example .env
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

## API reference

All paths are relative to the FastAPI base URL.

| Method | Endpoint | Purpose |
|:--|:--|:--|
| GET | `/` | Application identity |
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
```

### Frontend verification

```powershell
cd frontend
npm run typecheck
npm test
npm run build
```

The production frontend bundle is generated in `frontend/dist/`. It is excluded from Git.

## Development roadmap

| Stage | Milestone | Status |
|:--|:--|:--|
| 1 | Project initialization and environment setup | Complete |
| 2 | MovieLens and TMDB data collection, preprocessing | Complete |
| 3 | Feature engineering and semantic embeddings | Complete |
| 4 | Recommendation engine and offline experiments | Implemented |
| 5 | Interactive graph engine and explanations | Complete |
| 6 | FastAPI backend and API smoke tests | Complete |
| 7 | React frontend and full-stack integration | Merged |
| 8 | AWS deployment | Planned |
| 9 | Production testing and optimization | Planned |

### Production readiness

Stage 8 will focus on secure artifact storage, a production API endpoint, environment-based configuration, approved CORS origins, HTTPS, resource sizing, request limits, dependency reproducibility, logging and deployment validation. The application is currently a local development project; no hosted URL is claimed.

## Known limitations

- Catalog coverage is bounded by collected metadata and suitability validation, not every movie in existence.
- Historical V1 offline metrics do not establish the V2 user-facing recommendation quality.
- Historical MovieLens users are not real application accounts; authentication and saved user histories remain future work.
- Some poster images may be missing or fail to load. Graph canvas display uses external images, which may prevent image export.
- Real-data tests require local artifacts excluded from Git.
- Strict eligibility-regression assertions, fresh deployment checks and fresh V2 evaluation remain outstanding.

## Contributing

Contributions should be made through a feature branch and reviewed before merging into `main`. Include a description of behavior changes and test results. Do not commit API keys, private datasets, generated model files or local environment files.

## Data attribution

This project uses metadata from [TMDB](https://www.themoviedb.org/) and historical interaction data from [MovieLens](https://grouplens.org/datasets/movielens/). It is an independent educational software project, not affiliated with either provider. Review applicable usage, attribution and redistribution requirements before public deployment. No separate repository license is currently declared in the supplied source snapshot.

---

<div align="center">

**Never Watch Movie — One movie. Endless connections.**

[GitHub Repository](https://github.com/iamabhinav27/Never-Watch-Movie)

</div>
