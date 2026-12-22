from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request, HTTPException

from fastapi.middleware.cors import CORSMiddleware

from fastapi.responses import FileResponse

from fastapi.staticfiles import StaticFiles

from recommendation_engine.engine_v2 import (
    V2RecommendationEngine
)

from backend.routers.movies import (
    router as movies_router
)

from backend.routers.recommendations import (
    router as recommendations_router
)

from backend.routers.graph import (
    router as graph_router,
    GraphService
)

from backend.routers.chat import (
    router as chat_router
)


# ============================================================
# Application paths
# ============================================================

ROOT = Path(__file__).resolve().parents[1]

FRONTEND_DIST = (
    ROOT / "frontend" / "dist"
).resolve()

FRONTEND_INDEX = FRONTEND_DIST / "index.html"

FRONTEND_ASSETS = FRONTEND_DIST / "assets"


# ============================================================
# Application startup and shutdown
# ============================================================

@asynccontextmanager
async def lifespan(app: FastAPI):

    print("Loading Never Watch Movie V2 Engine...")

    app.state.engine = (
        V2RecommendationEngine.from_project(ROOT)
    )

    print("Recommendation engine loaded successfully")

    print(f"Total catalog: {app.state.engine.n}")

    print("Loading Graph Engine...")

    app.state.graph_service = GraphService(
        app.state.engine
    )

    print("Graph engine loaded successfully")

    print("All backend services initialized")

    if FRONTEND_INDEX.is_file():

        print("Production React frontend available")

    else:

        print("Running in backend-only mode")

    try:

        yield

    finally:

        app.state.graph_service = None

        app.state.engine = None

        print("Backend services stopped")


# ============================================================
# Initialize FastAPI application
# ============================================================

app = FastAPI(

    title="Never Watch Movie API",

    description=(
        "AI-powered movie recommendation "
        "and graph discovery platform"
    ),

    version="2.0.0",

    lifespan=lifespan
)


# ============================================================
# Local development CORS configuration
# ============================================================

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

    allow_headers=[
        "Content-Type",
        "Authorization"
    ]
)


# ============================================================
# Register API routers
# ============================================================

API_ROUTERS = (
    movies_router,
    recommendations_router,
    graph_router,
    chat_router
)

for api_router in API_ROUTERS:

    # Production same-origin API endpoints

    app.include_router(
        api_router,
        prefix="/api"
    )

    # Preserve existing local API endpoints

    app.include_router(
        api_router,
        include_in_schema=False
    )


# ============================================================
# API information
# ============================================================

@app.get("/api")
@app.get("/api/", include_in_schema=False)
def api_home():

    return {
        "project": "Never Watch Movie",

        "version": "2.0.0",

        "status": "running",

        "frontend_available": (
            FRONTEND_INDEX.is_file()
        )
    }


# ============================================================
# Health-check endpoints
# ============================================================

@app.get("/health")
@app.get("/api/health")
def health(request: Request):

    engine = request.app.state.engine

    graph = request.app.state.graph_service

    return {

        "status": "healthy",

        "catalog_size": int(engine.n),

        "indexed_movies": int(
            engine.search_index.indexed_count
        ),

        "embedding_shape": list(
            engine.e.shape
        ),

        "future_catalog_target": 10000,

        "provenance": engine.provenance,

        "graph_engine": "loaded",

        "graph_candidates": len(graph.approved),

        "frontend_available": (
            FRONTEND_INDEX.is_file()
        )
    }


# ============================================================
# Serve compiled frontend assets
# ============================================================

if FRONTEND_ASSETS.is_dir():

    app.mount(

        "/assets",

        StaticFiles(
            directory=str(FRONTEND_ASSETS)
        ),

        name="frontend-assets"
    )


# ============================================================
# Frontend homepage
# ============================================================

@app.get("/", include_in_schema=False)
def home():

    if FRONTEND_INDEX.is_file():

        return FileResponse(
            FRONTEND_INDEX,
            media_type="text/html",
            headers={
                "Cache-Control": "no-cache"
            }
        )

    # Preserve backend-only development mode

    return api_home()


# ============================================================
# React single-page application routing
# ============================================================

@app.get("/{path:path}", include_in_schema=False)
def frontend_route(path: str):

    if not FRONTEND_INDEX.is_file():

        raise HTTPException(
            status_code=404,
            detail="Frontend build unavailable"
        )

    # Do not return HTML for unknown API routes

    first_segment = path.split("/", 1)[0]

    if (
        first_segment in {
            "api",
            "movies",
            "recommend",
            "graph"
        }
        or (
            path.startswith("chat/")
            and path != "chat/"
        )
    ):

        raise HTTPException(
            status_code=404,
            detail="API endpoint not found"
        )

    # Serve actual frontend files when available

    requested_file = (
        FRONTEND_DIST / path
    ).resolve()

    if not requested_file.is_relative_to(
        FRONTEND_DIST
    ):

        raise HTTPException(
            status_code=404,
            detail="File not found"
        )

    if requested_file.is_file():

        return FileResponse(
            requested_file
        )

    # Missing static files should return 404

    if Path(path).suffix:

        raise HTTPException(
            status_code=404,
            detail="File not found"
        )

    # React Router handles application page routes

    return FileResponse(

        FRONTEND_INDEX,

        media_type="text/html",

        headers={
            "Cache-Control": "no-cache"
        }
    )