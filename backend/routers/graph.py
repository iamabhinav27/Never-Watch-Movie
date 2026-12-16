
import sys
from pathlib import Path
from functools import lru_cache

import numpy as np

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

from demo_graph import load_graph
from graph_expand_v2 import build_payload
from compare_graph_weights import NEW, weighted_scores
from graph_v3 import collection, boosted
from finalize_stage5 import explain, snapshot, expand

router = APIRouter(prefix="/graph", tags=["Movie Graph"])

class ExpansionRequest(BaseModel):
    seed_id: int
    visible_ids: list[int] = Field(
        min_length=1,
        max_length=100
    )

class GraphService:

    def __init__(self, engine):

        self.engine = engine

        graph, metadata = load_graph(ROOT)

        self.ids = [int(i) for i in engine.ids]

        self.approved = (
            set(graph) & set(metadata) & set(self.ids)
        )

        self.metadata = {
            i: metadata[i]
            for i in self.approved
        }

        self.mask = np.array(
            [i in self.approved for i in self.ids],
            dtype=bool
        )

        self.collections = [
            collection(v)
            for v in engine.movies.collection_id
        ]

    def validate_movie(self, movie_id):

        if movie_id not in self.approved:
            raise HTTPException(
                status_code=404,
                detail="Movie unavailable in showcase graph"
            )

    @lru_cache(maxsize=32)
    def arrays(self, movie_id):

        self.validate_movie(movie_id)

        i = self.engine.pos[movie_id]

        _, components, available = (
            self.engine._components(i)
        )

        same = np.array([
            self.collections[i] is not None
            and c == self.collections[i]
            for c in self.collections
        ])

        scores = boosted(
            weighted_scores(
                components,
                available,
                NEW
            ),
            same
        )

        return scores, components, available, same

    def rank(self, movie_id, limit):

        candidates = self.mask.copy()

        candidates[
            self.engine.pos[movie_id]
        ] = False

        indices = self.engine._rank(
            self.arrays(movie_id)[0],
            candidates,
            limit,
            0.15
        )

        return [self.ids[j] for j in indices]

    def score(self, a, b):

        self.validate_movie(b)

        return float(
            self.arrays(a)[0][self.engine.pos[b]]
        )

    def explanation(self, a, b):

        self.validate_movie(b)

        _, components, available, same = self.arrays(a)

        j = self.engine.pos[b]

        return explain(
            {k: components[k][j] for k in NEW},
            {k: available[k][j] for k in NEW},
            same[j]
        )

    @lru_cache(maxsize=8)
    def payload(self, seed_id):

        self.validate_movie(seed_id)

        return build_payload(
            seed_id,
            self.rank,
            self.score,
            self.metadata
        )

def get_service(request):

    return request.app.state.graph_service

@router.get("/explain")
def explain_connection(
    source_id: int,
    target_id: int,
    request: Request
):

    service = get_service(request)

    return {
        "source_id": source_id,
        "target_id": target_id,
        **service.explanation(source_id, target_id)
    }

@router.get("/{movie_id}")
def initial_graph(movie_id: int, request: Request):

    service = get_service(request)

    payload = service.payload(movie_id)

    return snapshot(
        payload,
        service.explanation
    )

@router.post("/expand/{movie_id}")
def expand_graph(
    movie_id: int,
    body: ExpansionRequest,
    request: Request
):

    service = get_service(request)

    service.validate_movie(movie_id)

    payload = service.payload(body.seed_id)

    try:
        return expand(
            payload,
            set(body.visible_ids),
            movie_id,
            service.explanation
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc)
        )