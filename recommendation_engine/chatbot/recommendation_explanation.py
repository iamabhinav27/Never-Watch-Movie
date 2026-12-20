"""Explain the last ranked results using actual engine contributions, not LLM guesses."""
import math
from recommendation_engine.engine import normset
import re
import unicodedata

from backend.routers.movies import serialize_movie
from recommendation_engine.chatbot.conversation import load_recent_results
from recommendation_engine.chatbot.movie_queries import allowed_row, resolve_title

LABELS = {
    "quality": "Movie quality", "genre": "Genre overlap",
    "storyline": "Storyline relevance", "mood": "Mood match",
    "favorite_movie": "Favorite movie similarity", "plot": "Plot semantics",
    "keywords": "Story keywords", "director": "Director overlap", "cast": "Cast overlap",
}


def _target(message):
    """Classify explanation requests before discovery; tolerate common typos."""
    text = re.sub(r"\s+", " ", message.strip().rstrip("?! .").strip())
    lower = text.casefold()
    # Correct only the question verb, not movie names.
    verb = r"(?:recom{1,2}m?end|reccomend|recommend|suggest|choose|pick|select)"
    # Negative explanations are NOT negative discovery preferences.
    match = re.fullmatch(
        rf"(?:why (?:did you not|didn't you|didnt you|have you not|haven't you) {verb}|why not|how come you (?:did not|didn't) {verb})\s+(.+)",
        text, re.I
    )
    if not match:
        match = re.fullmatch(r"why (?:was|is) (.+?) (?:not recommended|not suggested|not selected|missing|excluded)", text, re.I)
    if match:
        return ("absent", match.group(1))
    plural = r"(?:these|those|the|all(?: the)?) (?:movies|films|recommendations|results|matches)|them|these|those"
    if re.fullmatch(
        rf"(?:why (?:only |just )?(?:{plural})(?: only| just)?|"
        rf"why (?:did you |have you )?(?:only |just )?{verb} (?:only |just )?(?:{plural})(?: only| just| specifically)?|"
        rf"explain (?:{plural}|the list|the recommendations)|"
        rf"why (?:only|just) (?:\d+|one|two|three|four|five|six|seven|eight|nine|ten)(?: movies| films| results| recommendations)?)",
        lower,
    ):
        return ("list", None)
    if re.fullmatch(
        rf"(?:why (?:this|that)(?: (?:movie|film|match|recommendation))?|"
        rf"why (?:did you )?{verb} (?:this|that|it)(?: (?:movie|film))?|"
        rf"explain (?:this|that|the) (?:match|recommendation))", lower
    ):
        return ("first", None)
    match = re.fullmatch(
        rf"(?:why (?:did you |have you )?{verb}|explain (?:the )?recommendation (?:for|of))\s+(.+)",
        text, re.I
    )
    if match:
        return ("title", match.group(1))
    match = re.fullmatch(r"why was (.+?) (?:recommended|recomended|suggested|chosen|selected)", text, re.I)
    if match:
        return ("title", match.group(1))
    # Unknown why questions must never become a semantic discovery query.
    if re.match(r"^(?:why|how come)\b", lower):
        return ("clarify", None)
    return None


def _normalize(title):
    return "".join(c for c in unicodedata.normalize("NFKC", str(title)).casefold()
                   if c.isalnum())


def _matches(movie, title):
    year_match = re.fullmatch(r"(.+?)\s*\((\d{4})\)", title.strip())
    if year_match:
        title, year = year_match.groups()
        if str(movie.get("release_year")) not in (year, year + ".0"):
            return False
    query = _normalize(title)
    return bool(query) and any(query == _normalize(movie.get(key) or "")
                               for key in ("title", "original_title"))


def _strengths(factors):
    return sorted(((LABELS[key], float(value["contribution"]))
                        for key, value in factors.items()
                        if key in LABELS and math.isfinite(float(value["contribution"]))
                        and float(value["contribution"]) > 0),
                       key=lambda item: item[1], reverse=True)


def _filter_mismatches(row, preferences):
    """Only report filters actually implemented by questionnaire ranking."""
    reasons = []
    ranges = [
        ("runtime", preferences.min_runtime, preferences.max_runtime, "runtime", "minutes"),
        ("release_year", preferences.min_year, preferences.max_year, "release year", ""),
        ("vote_average", preferences.min_rating, None, "rating", ""),
    ]
    for key, low, high, label, unit in ranges:
        if low is None and high is None:
            continue
        try:
            value = float(row.get(key))
        except (ValueError, TypeError):
            value = math.nan
        if not math.isfinite(value):
            reasons.append(f"Missing {label} required by the filter")
        elif low is not None and value < low:
            reasons.append(f"{label.capitalize()} {value:g} {unit}".strip() + f" is below the minimum of {low:g}")
        elif high is not None and value > high:
            reasons.append(f"{label.capitalize()} {value:g} {unit}".strip() + f" exceeds the maximum of {high:g}")
    if preferences.languages and row.get("original_language") not in normset(preferences.languages):
        reasons.append("Original language does not match the selected languages")
    if preferences.genres and not (normset(row.get("genres", [])) & normset(preferences.genres)):
        reasons.append("No overlap with the selected genres")
    if preferences.favorite_movie_id == int(row["movie_id"]):
        reasons.append("The reference movie itself is excluded from its recommendations")
    return reasons


def _why_absent(engine, target, snapshot):
    row, error = resolve_title(engine, target)
    if error:
        return error
    mid = int(row["movie_id"])
    title = str(row["title"])
    for rank, entry in enumerate(snapshot["results"], 1):
        if int(entry["movie_id"]) == mid:
            return f"{title} was actually included at position {rank} in the previous results, with a {float(entry['score']) * 100:.1f}% ranking score."
    source_id = snapshot.get("source_movie_id")
    if source_id is not None:
        source = allowed_row(engine, int(source_id))
        if source is None:
            return "The previous reference movie is no longer available. Start a new search."
        if mid == int(source_id):
            return f"{title} was the reference movie, so it was not shown as a similar movie to itself."
        return f"{title} was not in the displayed similar-movie results. It may have ranked below the returned results or failed the similarity threshold; the previous snapshot does not establish the exact reason."
    preferences = snapshot.get("preferences")
    reasons = _filter_mismatches(row, preferences) if preferences is not None else []
    if reasons:
        return f"{title} did not satisfy the previous search filters: " + "; ".join(reasons) + ". Your original preferences remain unchanged."
    return (f"{title} is available in the eligible catalog but was not in the previous displayed results. "
            "It may have ranked lower or failed a relevance threshold. The saved result list does not establish which. "
            "I have not changed your search preferences.")


def explain_request(engine, message, session_id):
    intent = _target(message)
    if intent is None:
        return None

    def reply(text, results=None, **extra):
        results = results or []
        return {"intent": "recommendation_explanation", "status": "ok",
                "reply": text, "count": len(results), "results": results, **extra}

    kind, target = intent
    if kind == "clarify":
        return reply("I can explain your previous movie recommendations. Ask 'Why these movies?' or 'Why did you recommend [movie title]?'.")

    snapshot = load_recent_results(session_id)
    if snapshot is None or (not snapshot["results"] and kind != "absent"):
        return reply("I don't have a recent recommendation to explain. Ask for movies first, then ask why I recommended one.")

    if kind == "absent":
        return reply(_why_absent(engine, target, snapshot))

    candidates = []
    for entry in snapshot["results"]:
        row = allowed_row(engine, int(entry["movie_id"]))
        if row is not None:
            candidates.append((serialize_movie(row), entry))
    if not candidates:
        return reply("The previous recommendations are no longer available. Start a new search.")

    if kind == "list":
        source_id = snapshot.get("source_movie_id")
        source = allowed_row(engine, int(source_id)) if source_id is not None else None
        if source_id is not None and source is None:
            return reply("The previous source movie is no longer available. Start a new search.")
        lines = []
        for movie, entry in candidates:
            score = float(entry["score"])
            if not math.isfinite(score):
                continue
            factors = entry.get("contributions") or {}
            if source_id is not None:
                # Use the stored similarity score; do not rerun ranking for the list.
                # Detailed per-movie components are available on explicit title requests.
                reason = f"Similarity to {source['title']}."
            else:
                strongest = _strengths(factors)[:2]
                reason = ", ".join(f"{label}: {value * 100:.1f} points" for label, value in strongest)
                reason = reason or "No positive factor breakdown available."
            lines.append(f"{movie['title']} ({score * 100:.1f}% ranking score; {reason})")
        if not lines:
            return reply("The previous scores are unavailable. Start a new search.")
        text = (f"Your previous search returned {len(candidates)} eligible movie(s) in ranked order. "
                "The number displayed is bounded by the request limit, and results must pass the engine's filters and ranking thresholds. "
                "This does not mean these are the only movies in the catalog. "
                + "; ".join(lines) + ". "
                "These scores measure model ranking, not the probability you will enjoy a movie. "
                "Ask about a particular title for its detailed explanation.")
        return reply(text)

    if target:
        matches = [(movie, entry) for movie, entry in candidates if _matches(movie, target)]
        if len(matches) != 1:
            titles = "; ".join(f"{movie['title']} ({movie.get('release_year') or 'year unknown'})"
                               for movie, _ in (matches or candidates))
            return reply("Please specify one movie from your previous results: " + titles + ".")
        movie, entry = matches[0]
        lead = ""
    else:
        movie, entry = candidates[0]
        lead = "For the first movie in your previous results: " if len(candidates) > 1 else ""

    score = float(entry["score"])
    if not math.isfinite(score):
        return reply("The previous score is unavailable. Start a new search.")

    extra = {}
    factors = entry.get("contributions") or {}
    source_id = snapshot.get("source_movie_id")
    if source_id is not None:
        source = allowed_row(engine, int(source_id))
        if source is None:
            return reply("The previous source movie is no longer available. Start a new search.")
        explanation = engine.explain_similarity(int(source_id), int(movie["movie_id"]), region="IN")
        factors = explanation["components"]
        extra["explanation"] = explanation
        extra["source_movie"] = serialize_movie(source)
    elif factors:
        movie["contributions"] = factors

    strengths = _strengths(factors)
    reason = (" Its strongest weighted factors were " +
              ", ".join(f"{label} ({value * 100:.1f} points)" for label, value in strengths[:3]) + "."
              if strengths else " No positive factor contributions are available.")
    text = (lead + f"{movie['title']} received a {score * 100:.1f}% ranking score."
            + reason + " This is a model ranking score, not a probability that you will enjoy the movie.")
    if not target and len(candidates) > 1:
        text += " To explain another result, ask why I recommended it by title."
    movie["score"] = score
    return reply(text, [movie], **extra)
