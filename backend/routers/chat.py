from dataclasses import asdict
from uuid import UUID
from time import perf_counter

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field, field_validator

from backend.routers.recommendations import format_results
from recommendation_engine.eligibility import is_movie_eligible
from recommendation_engine.chatbot.intent_parser import parse_preferences
from recommendation_engine.chatbot.ollama_intent import augment_preferences, MODEL
from recommendation_engine.chatbot.movie_queries import movie_query
from recommendation_engine.chatbot.recommendation_explanation import explain_request
from recommendation_engine.engine import UserPreferences
from recommendation_engine.chatbot.conversation import (
    load_preferences, save_preferences, refine_preferences
)

router = APIRouter(prefix="/chat", tags=["Nebula AI"])


class ChatRequest(BaseModel):
    message: str = Field(min_length=3, max_length=1000)
    limit: int = Field(default=5, ge=1, le=10)
    session_id: UUID | None = None
    follow_up: bool = False
    ai_assist: bool = True

    @field_validator("message", mode="before")
    @classmethod
    def strip_message(cls, value):
        return value.strip() if isinstance(value, str) else value


@router.get("/health")
def chat_health(request: Request):
    ready = getattr(request.app.state, "engine", None) is not None
    return {
        "assistant": "Nebula AI",
        "status": "ready" if ready else "unavailable",
        "mode": "conversational_discovery",
        "llm_model": MODEL,
        "semantic_cache": request.app.state.engine.semantic_cache_info() if ready and hasattr(request.app.state.engine, "semantic_cache_info") else None
    }


def _rank_movies(engine, preferences, limit):
    rows = engine.questionnaire(preferences, top_k=100, region="IN")
    approved = [
        item for item in rows
        if int(item["movie_id"]) in engine.pos
        and is_movie_eligible(
            engine.movies.iloc[engine.pos[int(item["movie_id"])]], "IN"
        )
    ]
    return format_results(engine, approved, limit)


@router.post("/message")
def chat_message(body: ChatRequest, request: Request):
    started = perf_counter()
    engine = getattr(request.app.state, "engine", None)
    if engine is None:
        raise HTTPException(503, "Recommendation engine unavailable")

    session_id = str(body.session_id) if body.session_id else None

    ai = {"provider": "ollama", "model": MODEL, "status": "skipped",
          "inferred_genres": [], "inferred_moods": [], "cache_hit": False}
    timings = {"ollama_ms": 0.0, "ranking_ms": 0.0}

    def complete(payload):
        timings["total_ms"] = round((perf_counter() - started) * 1000, 2)
        return {**payload, "timings_ms": timings}
    try:
        explanation = explain_request(engine, body.message, session_id)
        if explanation is not None:
            return complete({"assistant": "Nebula AI", "session_id": session_id if load_preferences(session_id) is not None else None,
                    "ai": ai, **explanation})
        specific = movie_query(engine, body.message, body.limit)
        if specific is not None:
            if specific["intent"] == "similar_movies":
                preferences = UserPreferences(
                    favorite_movie_id=specific["source_movie"]["movie_id"],
                    min_runtime=60
                )
                session_id = save_preferences(preferences, session_id, results=specific["results"],
                                              source_movie_id=specific["source_movie"]["movie_id"])
            elif load_preferences(session_id) is None:
                session_id = None
            return complete({"assistant": "Nebula AI", "session_id": session_id, "ai": ai, **specific})

        if body.follow_up:
            previous = load_preferences(session_id)
            if previous is None:
                raise HTTPException(410, "Session expired or missing. Start a new search.")
            preferences = refine_preferences(
                previous, body.message, engine.options
            )
        else:
            preferences = parse_preferences(body.message, engine.options)

        original = preferences
        if body.ai_assist and not body.follow_up:
            ai_start = perf_counter()
            preferences, ai = augment_preferences(preferences, body.message, engine.options)
            timings["ollama_ms"] = round((perf_counter() - ai_start) * 1000, 2)
        elif not body.ai_assist:
            ai["status"] = "disabled"

        ranking_start = perf_counter()
        result = _rank_movies(engine, preferences, body.limit)
        # Only relax model-inferred labels, never explicitly requested filters.
        if ai["status"] == "applied" and result["count"] == 0:
            preferences = original
            result = _rank_movies(engine, preferences, body.limit)
            ai["status"] = "inference_no_matches_fallback"
            ai["inferred_genres"] = []
            ai["inferred_moods"] = []
        timings["ranking_ms"] = round((perf_counter() - ranking_start) * 1000, 2)
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc

    session_id = save_preferences(preferences, session_id, results=result["results"])

    reply = ("Here are some movies matching your preferences."
             if result["count"] else
             "No matching movies found. Try adjusting your preferences.")
    if ai["status"] == "applied":
        labels = ai["inferred_genres"] + ai["inferred_moods"]
        reply += " AI-inferred preferences: " + ", ".join(labels) + "."
    return complete({
        "assistant": "Nebula AI",
        "session_id": session_id,
        "reply": reply,
        "ai": ai,
        "preferences": asdict(preferences),
        **result
    })
