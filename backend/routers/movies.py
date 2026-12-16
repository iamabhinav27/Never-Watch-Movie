import math
import numpy as np
import json
import pandas as pd

from fastapi import APIRouter, HTTPException, Query, Request

router = APIRouter(
    prefix="/movies",
    tags=["Movies"]
)


def showcase_allowed(row):
    value = str(row["eligible_IN"]).strip().lower()
    adult = str(row["adult"]).strip().lower()

    return value in {"true", "1"} and adult == "false"


def clean_value(value):

    if value is None or value is pd.NA or value is pd.NaT:
        return None

    if isinstance(value, np.ndarray):
        return [clean_value(v) for v in value.tolist()]

    if isinstance(value, (list, tuple)):
        return [clean_value(v) for v in value]

    if isinstance(value, dict):
        return {
            str(k): clean_value(v)
            for k, v in value.items()
        }

    if isinstance(value, np.generic):
        return clean_value(value.item())

    if isinstance(value, float):
        return value if math.isfinite(value) else None

    if isinstance(value, pd.Timestamp):
        return value.isoformat()

    return value


def serialize_movie(row):

    fields = [
        "movie_id",
        "title",
        "original_title",
        "overview",
        "genres",
        "cast",
        "directors",
        "release_year",
        "release_date",
        "runtime",
        "original_language",
        "vote_average",
        "vote_count",
        "weighted_rating",
        "poster_url",
        "backdrop_path",
        "tagline",
        "collection_id",
        "certification_in",
        "certification_us"
    ]

    result = {
        field: clean_value(row[field])
        for field in fields
        if field in row.index
    }

    for field in ["genres", "cast", "directors"]:
        value = result.get(field)

        if isinstance(value, str):
            try:
                result[field] = json.loads(value)
            except ValueError:
                result[field] = [value]

    return result


@router.get("/search")
def search_movies(
    request: Request,
    q: str = Query(..., min_length=1, max_length=200),
    limit: int = Query(10, ge=1, le=20)
):
    engine = request.app.state.engine

    result = engine.search(q.strip())

    movies = []

    for item in result.get("results", []):
        movie_id = int(item["movie_id"])

        if movie_id not in engine.pos:
            continue

        row = engine.movies.iloc[engine.pos[movie_id]]

        if showcase_allowed(row):
            movies.append(serialize_movie(row))

    return {
        "query": q,
        "status": "ok" if movies else "not_found",
        "count": min(len(movies), limit),
        "results": movies[:limit]
    }


@router.get("/{movie_id}")
def movie_details(movie_id: int, request: Request):

    engine = request.app.state.engine

    if movie_id not in engine.pos:
        raise HTTPException(
            status_code=404,
            detail="Movie not found"
        )

    row = engine.movies.iloc[engine.pos[movie_id]]

    if not showcase_allowed(row):
        raise HTTPException(
            status_code=404,
            detail="Movie unavailable"
        )

    return serialize_movie(row)