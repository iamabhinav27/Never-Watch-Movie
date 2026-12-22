import os
import re

from dataclasses import asdict
from uuid import UUID
from time import perf_counter

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field, field_validator

from backend.routers.recommendations import format_results

from recommendation_engine.eligibility import is_movie_eligible

from recommendation_engine.chatbot.intent_parser import (
    parse_preferences
)

from recommendation_engine.chatbot.ollama_intent import (
    augment_preferences,
    MODEL
)

from recommendation_engine.chatbot.semantic_intent import (
    augment_semantic_preferences,
    MODEL as SEMANTIC_MODEL
)

from recommendation_engine.chatbot.movie_queries import (
    movie_query
)

from recommendation_engine.chatbot.catalog_questions import (
    catalog_question,
    GENRE_ALIASES,
    SUPPORTED_GENRES
)

from recommendation_engine.chatbot.recommendation_explanation import (
    explain_request
)

from recommendation_engine.engine import UserPreferences

from recommendation_engine.chatbot.conversation import (
    load_preferences,
    save_preferences,
    refine_preferences
)


# ============================================================
# Router configuration
# ============================================================

router = APIRouter(
    prefix="/chat",
    tags=["Nebula AI"]
)


# ============================================================
# AI provider configuration
# ============================================================

AI_PROVIDER = os.getenv(
    "NVM_AI_PROVIDER",
    "ollama"
).strip().lower()

if AI_PROVIDER not in {"ollama", "semantic"}:

    raise RuntimeError(
        "Unsupported Nebula AI provider"
    )

AI_MODEL = (
    SEMANTIC_MODEL
    if AI_PROVIDER == "semantic"
    else MODEL
)


# ============================================================
# Chat request schema
# ============================================================

class ChatRequest(BaseModel):

    message: str = Field(
        min_length=3,
        max_length=1000
    )

    limit: int = Field(
        default=5,
        ge=1,
        le=10
    )

    session_id: UUID | None = None

    follow_up: bool = False

    ai_assist: bool = True

    @field_validator("message", mode="before")
    @classmethod
    def strip_message(cls, value):

        return (
            value.strip()
            if isinstance(value, str)
            else value
        )


# ============================================================
# Health endpoint
# ============================================================

@router.get("/health")
def chat_health(request: Request):

    engine = getattr(
        request.app.state,
        "engine",
        None
    )

    ready = engine is not None

    return {
        "assistant": "Nebula AI",

        "status": (
            "ready"
            if ready
            else "unavailable"
        ),

        "mode": "conversational_discovery",

        "llm_model": (
            MODEL
            if AI_PROVIDER == "ollama"
            else None
        ),

        "provider": AI_PROVIDER,

        "inference_model": AI_MODEL,

        "semantic_cache": (
            engine.semantic_cache_info()
            if ready and hasattr(
                engine,
                "semantic_cache_info"
            )
            else None
        )
    }


# ============================================================
# Movie recommendation ranking
# ============================================================

def _rank_movies(engine, preferences, limit):

    rows = engine.questionnaire(
        preferences,
        top_k=100,
        region="IN"
    )

    approved = [

        item

        for item in rows

        if int(item["movie_id"]) in engine.pos

        and is_movie_eligible(
            engine.movies.iloc[
                engine.pos[int(item["movie_id"])]
            ],
            "IN"
        )
    ]

    return format_results(
        engine,
        approved,
        limit
    )


# ============================================================
# Normalize genre-specific movie questions
# ============================================================

def _normalize_catalog_question(message):

    text = re.sub(
        r"\s+",
        " ",
        message.strip()
    ).rstrip("?!.").strip()

    genre_terms = (
        set(SUPPORTED_GENRES)
        | set(GENRE_ALIASES)
    )

    genre_pattern = "|".join(
        re.escape(genre)
        for genre in sorted(
            genre_terms,
            key=len,
            reverse=True
        )
    )

    pattern = (
        r"is\s+(.+?)\s+"
        r"(?:a\s+|an\s+)?"
        rf"({genre_pattern})"
        r"\s+(?:movie|film)"
    )

    match = re.fullmatch(
        pattern,
        text,
        re.IGNORECASE
    )

    if match:

        title = match.group(1).strip()

        genre = match.group(2).casefold()

        genre = GENRE_ALIASES.get(
            genre,
            genre
        )

        return f"can i watch {title} for {genre}"

    return message


# ============================================================
# Main chat endpoint
# ============================================================

@router.post("/message")
def chat_message(
    body: ChatRequest,
    request: Request
):

    started = perf_counter()

    engine = getattr(
        request.app.state,
        "engine",
        None
    )

    if engine is None:

        raise HTTPException(
            status_code=503,
            detail="Recommendation engine unavailable"
        )

    session_id = (
        str(body.session_id)
        if body.session_id
        else None
    )

    ai = {
        "provider": AI_PROVIDER,
        "model": AI_MODEL,
        "status": "skipped",
        "inferred_genres": [],
        "inferred_moods": [],
        "cache_hit": False
    }

    timings = {
        "ollama_ms": 0.0,
        "inference_ms": 0.0,
        "ranking_ms": 0.0
    }

    # Add total response processing time

    def complete(payload):

        timings["total_ms"] = round(
            (perf_counter() - started) * 1000,
            2
        )

        return {
            **payload,
            "timings_ms": timings
        }

    # Preserve existing recommendation context

    def active_session():

        if (
            session_id is not None
            and load_preferences(session_id) is not None
        ):

            return session_id

        return None

    try:

        # ====================================================
        # 1. Recommendation explanations
        # ====================================================

        explanation = explain_request(
            engine,
            body.message,
            session_id
        )

        if explanation is not None:

            return complete({
                "assistant": "Nebula AI",

                "session_id": active_session(),

                "ai": ai,

                **explanation
            })

        # ====================================================
        # 2. Direct catalog questions
        # ====================================================

        normalized_message = _normalize_catalog_question(
            body.message
        )

        catalog_result = catalog_question(
            engine,
            normalized_message,
            session_id
        )

        if catalog_result is not None:

            return complete({
                "assistant": "Nebula AI",

                "session_id": active_session(),

                "ai": ai,

                **catalog_result
            })

        # ====================================================
        # 3. Movie comparisons, details and similar movies
        # ====================================================

        specific = movie_query(
            engine,
            body.message,
            body.limit
        )

        if specific is not None:

            if specific["intent"] == "similar_movies":

                source_movie_id = (
                    specific["source_movie"]["movie_id"]
                )

                preferences = UserPreferences(
                    favorite_movie_id=source_movie_id,
                    min_runtime=60
                )

                session_id = save_preferences(
                    preferences,
                    session_id,
                    results=specific["results"],
                    source_movie_id=source_movie_id
                )

            else:

                session_id = active_session()

            return complete({
                "assistant": "Nebula AI",

                "session_id": session_id,

                "ai": ai,

                **specific
            })

        # ====================================================
        # 4. Contextual preference refinement
        # ====================================================

        if body.follow_up:

            previous = load_preferences(
                session_id
            )

            if previous is None:

                raise HTTPException(
                    status_code=410,
                    detail=(
                        "Session expired or missing. "
                        "Start a new search."
                    )
                )

            preferences = refine_preferences(
                previous,
                body.message,
                engine.options
            )

        else:

            # New movie recommendation request

            preferences = parse_preferences(
                body.message,
                engine.options
            )

        original = preferences

        # ====================================================
        # 5. AI-assisted preference extraction
        # ====================================================

        if body.ai_assist and not body.follow_up:

            ai_start = perf_counter()

            # Lightweight AI for deployment

            if AI_PROVIDER == "semantic":

                preferences, ai = (
                    augment_semantic_preferences(
                        preferences,
                        body.message,
                        engine
                    )
                )

            # Local Qwen3-powered Ollama provider

            else:

                preferences, ai = augment_preferences(
                    preferences,
                    body.message,
                    engine.options
                )

            timings["inference_ms"] = round(
                (perf_counter() - ai_start) * 1000,
                2
            )

            if AI_PROVIDER == "ollama":

                timings["ollama_ms"] = (
                    timings["inference_ms"]
                )

        elif not body.ai_assist:

            ai["status"] = "disabled"

        # ====================================================
        # 6. Movie recommendation ranking
        # ====================================================

        ranking_start = perf_counter()

        result = _rank_movies(
            engine,
            preferences,
            body.limit
        )

        # Relax only AI-inferred preferences.
        # Explicit user filters remain unchanged.

        if (
            ai["status"] == "applied"
            and result["count"] == 0
        ):

            preferences = original

            result = _rank_movies(
                engine,
                preferences,
                body.limit
            )

            ai["status"] = (
                "inference_no_matches_fallback"
            )

            ai["inferred_genres"] = []

            ai["inferred_moods"] = []

        timings["ranking_ms"] = round(
            (perf_counter() - ranking_start) * 1000,
            2
        )

    except ValueError as exc:

        raise HTTPException(
            status_code=400,
            detail=str(exc)
        ) from exc

    # ========================================================
    # 7. Save conversation context
    # ========================================================

    session_id = save_preferences(
        preferences,
        session_id,
        results=result["results"]
    )

    # ========================================================
    # 8. Generate recommendation response
    # ========================================================

    if result["count"]:

        reply = (
            "Here are some movies matching "
            "your preferences."
        )

    else:

        reply = (
            "No matching movies found. "
            "Try adjusting your preferences."
        )

    if ai["status"] == "applied":

        labels = (
            ai["inferred_genres"]
            + ai["inferred_moods"]
        )

        if labels:

            reply += (
                " AI-inferred preferences: "
                + ", ".join(labels)
                + "."
            )

    # ========================================================
    # 9. Return final response
    # ========================================================

    return complete({
        "assistant": "Nebula AI",

        "session_id": session_id,

        "reply": reply,

        "ai": ai,

        "preferences": asdict(preferences),

        **result,

        "intent": "recommendation"
    })