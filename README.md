# Never Watch Movie

**Discover Movies. Explore Connections.**

## Overview

Never Watch Movie is a machine learning-powered movie recommendation and interactive graph exploration platform designed to transform traditional movie discovery into an intelligent, visually connected experience.

The platform combines content-based filtering, preference-based recommendations, weighted similarity scoring, and graph algorithms to help users discover movies aligned with their interests.

## Planned Features

### Phase 1 — Intelligent Recommendations

- Questionnaire-based movie discovery
- Genre and mood-based recommendations
- Content-based filtering
- Weighted movie similarity scoring
- Personalized recommendation ranking
- Explainable recommendations

### Phase 2 — Interactive Movie Graph

- Movies represented as graph nodes
- Weighted similarity-based connections
- Interactive graph visualization
- Dynamic node expansion
- Similarity threshold filtering
- BFS and DFS graph traversal
- Shortest-path discovery between movies

### Future Enhancements

- User authentication
- Personalized watchlists
- Collaborative filtering
- Hybrid recommendation system
- Semantic movie similarity
- Cloud deployment on AWS

## Technology Stack

| Layer | Technology |
|---|---|
| Programming Languages | Python, JavaScript |
| Machine Learning | Scikit-learn |
| Data Processing | Pandas, NumPy, SciPy |
| Data Visualization | Matplotlib, Seaborn |
| Graph Engine | NetworkX |
| Backend | FastAPI |
| Frontend | React, Vite |
| Graph Visualization | Cytoscape.js |
| Data Sources | MovieLens, TMDB |
| Testing | Pytest, Postman |
| Version Control | Git, GitHub |
| Planned Deployment | Docker, AWS |

## Project Structure

| Directory | Description |
|---|---|
| data/ | Raw and processed datasets |
| notebooks/ | Data analysis and ML experiments |
| recommendation_engine/ | Movie recommendation algorithms |
| graph_engine/ | Graph construction and traversal |
| backend/ | REST API services |
| frontend/ | Interactive user interface |
| tests/ | Automated testing |
| docs/ | Technical documentation |
| deployment/ | Cloud and container configurations |

## Development Roadmap

- [x] Stage 1 — Project planning and environment setup (local foundation)
- [ ] Stage 2 — Dataset collection
- [ ] Stage 3 — Data preprocessing and exploratory analysis
- [ ] Stage 4 — Recommendation engine
- [ ] Stage 5 — Graph engine
- [ ] Stage 6 — Backend development
- [ ] Stage 7 — Frontend development
- [ ] Stage 8 — Advanced features and database integration
- [ ] Stage 9 — Testing and optimization
- [ ] Stage 10 — AWS deployment and documentation

## Local Environment Setup

Prerequisites:

- Python 3.12
- Node.js
- Git

Create a Python virtual environment:

`py -3.12 -m venv .venv`

Activate the environment on Windows:

`.\.venv\Scripts\Activate.ps1`

Install dependencies:

`python -m pip install -r requirements.txt`

Verify dependencies:

`python -m pip check`

## Project Status

Under active development. The project currently focuses on establishing a modular and scalable foundation for the recommendation and graph engines.

## Developer

Abhinav Singh