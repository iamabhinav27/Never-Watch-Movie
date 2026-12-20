from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from recommendation_engine.engine_v2 import V2RecommendationEngine
from backend.routers.movies import router as movies_router
from backend.routers.recommendations import router as recommendations_router
from backend.routers.graph import router as graph_router, GraphService
from backend.routers.chat import router as chat_router


ROOT = Path(__file__).resolve().parents[1]


# Application startup and shutdown
@asynccontextmanager
async def lifespan(app: FastAPI):

    print("Loading Never Watch Movie V2 Engine...")

    app.state.engine = V2RecommendationEngine.from_project(ROOT)

    print("Recommendation engine loaded successfully")
    print(f"Total catalog: {app.state.engine.n}")

    print("Loading Graph Engine...")

    app.state.graph_service = GraphService(app.state.engine)

    print("Graph engine loaded successfully")
    print("All backend services initialized")

    try:
        yield

    finally:
        app.state.graph_service = None
        app.state.engine = None

        print("Backend services stopped")


# Initialize FastAPI application
app = FastAPI(
    title="Never Watch Movie API",
    description="Movie recommendation and graph discovery backend",
    version="2.0.0",
    lifespan=lifespan
)


# CORS configuration for React frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    ],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "Authorization"]
)


# Register all API routers
app.include_router(movies_router)
app.include_router(recommendations_router)
app.include_router(graph_router)
app.include_router(chat_router)


# Homepage
@app.get("/")
def home():

    return {
        "project": "Never Watch Movie",
        "version": "2.0.0",
        "status": "running"
    }


# Health-check endpoint
@app.get("/health")
def health(request: Request):

    engine = request.app.state.engine
    graph = request.app.state.graph_service

    return {
        "status": "healthy",
        "catalog_size": int(engine.n),
        "indexed_movies": int(engine.search_index.indexed_count),
        "embedding_shape": list(engine.e.shape),
        "future_catalog_target": 10000,
        "provenance": engine.provenance,
        "graph_engine": "loaded",
        "graph_candidates": len(graph.approved)
    }