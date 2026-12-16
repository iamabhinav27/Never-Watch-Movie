
from fastapi import APIRouter, HTTPException, Query, Request
from pydantic import BaseModel, Field

from recommendation_engine.engine import UserPreferences
from backend.routers.movies import serialize_movie, showcase_allowed

router = APIRouter(
    prefix="/recommend",
    tags=["Recommendations"]
)


class QuestionnaireRequest(BaseModel):
    genres: list[str] = Field(default_factory=list)
    moods: list[str] = Field(default_factory=list)
    storyline: str | None = Field(default=None, max_length=1000)
    languages: list[str] = Field(default_factory=list)

    min_runtime: int | None = Field(default=None, ge=0)
    max_runtime: int | None = Field(default=None, ge=0)

    min_year: int | None = Field(default=None, ge=0)
    max_year: int | None = Field(default=None, ge=0)

    min_rating: float | None = Field(default=None, ge=0, le=10)
    favorite_movie_id: int | None = None

    limit: int = Field(default=10, ge=1, le=20)


def format_results(engine, rows, limit):

    results = []

    for item in rows:
        movie_id = int(item["movie_id"])

        if movie_id not in engine.pos:
            continue

        row = engine.movies.iloc[engine.pos[movie_id]]

        if not showcase_allowed(row):
            continue

        movie = serialize_movie(row)
        movie["score"] = float(item["score"])

        if "contributions" in item:
            movie["contributions"] = item["contributions"]

        if "preference_relevance" in item:
            movie["preference_relevance"] = item[
                "preference_relevance"
            ]

        results.append(movie)

        if len(results) >= limit:
            break

    return {
        "status": "ok",
        "count": len(results),
        "results": results
    }


def validate_movie(engine, movie_id):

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


# Popular movies
@router.get("/popular")
def popular_movies(
    request: Request,
    limit: int = Query(10, ge=1, le=20)
):
    engine = request.app.state.engine

    rows = engine.popular(top_k=100)

    return format_results(engine, rows, limit)


# Genre recommendations
@router.get("/genre")
def genre_movies(
    request: Request,
    genre: str = Query(..., min_length=1),
    limit: int = Query(10, ge=1, le=20)
):
    engine = request.app.state.engine

    genres = [
        g.strip()
        for g in genre.split(",")
        if g.strip()
    ]

    try:
        rows = engine.by_genre(genres, top_k=100)

        return format_results(engine, rows, limit)

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc)
        )


# Questionnaire recommendations
@router.post("/questionnaire")
def questionnaire(
    body: QuestionnaireRequest,
    request: Request
):
    engine = request.app.state.engine

    if body.favorite_movie_id is not None:
        validate_movie(engine, body.favorite_movie_id)

    preferences = UserPreferences(
        **body.model_dump(exclude={"limit"})
    )

    try:
        rows = engine.questionnaire(
            preferences,
            top_k=100
        )

        return format_results(
            engine,
            rows,
            body.limit
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc)
        )


# Similar movies
@router.get("/similar/{movie_id}")
def similar_movies(
    movie_id: int,
    request: Request,
    limit: int = Query(10, ge=1, le=20)
):
    engine = request.app.state.engine

    validate_movie(engine, movie_id)

    rows = engine.similar(
        movie_id,
        top_k=100,
        method="semantic_weighted"
    )

    return format_results(engine, rows, limit)


# Personalized recommendations
@router.get("/personalized/{user_id}")
def personalized_movies(
    user_id: int,
    request: Request,
    limit: int = Query(10, ge=1, le=20)
):
    engine = request.app.state.engine

    response = engine.personalized(
        user_id,
        top_k=100
    )

    result = format_results(
        engine,
        response["results"],
        limit
    )

    result["method"] = response["method"]

    return result
