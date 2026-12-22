"""Lightweight semantic preference inference for Nebula AI."""

from dataclasses import replace
import numpy as np


MODEL = "sentence-transformers/all-MiniLM-L6-v2"

GENRES = {
    "science fiction": "Science fiction stories about futuristic technology, robots, outer space and distant planets",
    "adventure": "Exciting journeys, exploration, quests and discovering hidden places",
    "comedy": "Funny stories, humorous situations, jokes and hilarious misunderstandings",
    "romance": "Love stories and developing romantic relationships",
    "animation": "Animated movies, cartoons and animated characters",
    "fantasy": "Magic, imaginary worlds and mythical creatures",
    "mystery": "Solving puzzles, uncovering secrets and investigating mysteries",
    "family": "Heartwarming stories about family, friendship and togetherness",
    "drama": "Emotional stories about personal relationships and life challenges",
    "action": "Fast-paced action, heroes and exciting challenges"
}

MOODS = {
    "feel-good": "A cheerful, uplifting and heartwarming story",
    "thought-provoking": "An intellectually stimulating story about complex ideas",
    "exciting": "An energetic adventure full of discovery",
    "emotional": "A moving story about meaningful relationships",
    "suspenseful": "A mysterious story with unexpected discoveries",
    "inspirational": "A motivational story about perseverance and overcoming challenges",
    "relaxing": "A gentle, lighthearted and comforting story"
}


def _scores(engine, vector, prototypes, allowed):

    scores = []

    for label, description in prototypes.items():

        if label not in allowed:
            continue

        reference = engine.query_embedding(description)

        score = float(np.dot(vector, reference))

        scores.append((label, score))

    return sorted(scores, key=lambda item: (-item[1], item[0]))


def _select_genres(scores):

    if not scores or scores[0][1] < 0.32:
        return []

    if len(scores) > 1:
        margin = scores[0][1] - scores[1][1]

        if margin < 0.025:
            return []

    return [scores[0][0]]


def _select_moods(scores):

    if not scores or scores[0][1] < 0.30:
        return []

    best = scores[0][1]

    return [
        label
        for label, score in scores
        if score >= 0.30 and best - score <= 0.07
    ][:2]


def augment_semantic_preferences(
    preferences,
    message,
    engine
):

    info = {
        "provider": "semantic",
        "model": MODEL,
        "status": "skipped",
        "inferred_genres": [],
        "inferred_moods": [],
        "cache_hit": False
    }

    # Never overwrite explicit user preferences.
    if preferences.genres and preferences.moods:
        return preferences, info

    try:

        vector = engine.query_embedding(message)

        changes = {}

        if not preferences.genres:

            genre_scores = _scores(
                engine,
                vector,
                GENRES,
                engine.options["genres"]
            )

            inferred = _select_genres(genre_scores)

            if inferred:
                changes["genres"] = inferred
                info["inferred_genres"] = inferred

        if not preferences.moods:

            mood_scores = _scores(
                engine,
                vector,
                MOODS,
                engine.options["moods"]
            )

            inferred = _select_moods(mood_scores)

            if inferred:
                changes["moods"] = inferred
                info["inferred_moods"] = inferred

        info["status"] = (
            "applied" if changes else "no_inference"
        )

        return replace(preferences, **changes), info

    except (ValueError, RuntimeError, OSError):
        info["status"] = "fallback"
        return preferences, info