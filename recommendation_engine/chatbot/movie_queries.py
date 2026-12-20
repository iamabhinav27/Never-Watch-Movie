"""Catalog-grounded movie requests for Nebula AI."""
import re

from backend.routers.movies import serialize_movie, showcase_allowed
from backend.routers.recommendations import format_results
from recommendation_engine.eligibility import is_movie_eligible


def allowed_row(engine, movie_id):
    if movie_id not in engine.pos:
        return None
    row = engine.movies.iloc[engine.pos[movie_id]]
    if showcase_allowed(row) and is_movie_eligible(row, "IN"):
        return row
    return None


def resolve_title(engine, title):
    matches = engine.search(title.strip(' "'), top_k=100, region="IN")
    rows = []
    for item in matches.get("results", []):
        row = allowed_row(engine, int(item["movie_id"]))
        if item.get("match_type") == "exact" and row is not None:
            rows.append(row)
    if len(rows) != 1:
        if rows:
            choices = "; ".join(
                f"{r['title']} ({r['release_year']})" for r in rows[:5]
            )
            return None, f"Multiple matches. Specify the title and year: {choices}."
        return None, "No exact eligible movie found. Try the full title and release year."
    return rows[0], None


def movie_query(engine, message, limit):
    text = message.strip().rstrip("?!").strip()
    similar = re.fullmatch(
        r"(?:recommend\s+)?(?:movies|films|something)\s+(?:like|similar to)\s+(.+)|(?:find\s+)?(?:movies\s+)?similar to\s+(.+)",
        text, re.IGNORECASE
    )
    details = re.fullmatch(r"(?:tell me about|details (?:for|of|about))\s+(.+)", text, re.IGNORECASE)
    compare = re.fullmatch(r"(?:compare|explain similarity between)\s+(.+?)\s+(?:vs\.?|and)\s+(.+)", text, re.IGNORECASE)

    if not (similar or details or compare):
        return None

    def empty(reply):
        return dict(intent="clarification", reply=reply, status="ok", count=0, results=[])

    if compare:
        first, error = resolve_title(engine, compare.group(1))
        if error:
            return empty(error)
        second, error = resolve_title(engine, compare.group(2))
        if error:
            return empty(error)
        a, b = int(first["movie_id"]), int(second["movie_id"])
        if a == b:
            return empty("Choose two different movies.")
        explanation = engine.explain_similarity(a, b, region="IN")
        return dict(
            intent="comparison", status="ok", count=2,
            results=[serialize_movie(first), serialize_movie(second)],
            reply=f"Here is a comparison of {first['title']} and {second['title']}.",
            explanation=explanation,
            score_method="semantic_weighted"
        )

    title = next(g for g in similar.groups() if g is not None) if similar else details.group(1)
    row, error = resolve_title(engine, title)
    if error:
        return empty(error)
    mid = int(row["movie_id"])
    source = serialize_movie(row)
    if details:
        return dict(intent="movie_details", status="ok", count=1, results=[source],
                    reply=f"Here are the catalog details for {row['title']}.")

    candidates = engine.similar(mid, top_k=100, region="IN", method="semantic_weighted")
    approved = [
        item for item in candidates
        if int(item["movie_id"]) != mid and allowed_row(engine, int(item["movie_id"])) is not None
    ]
    result = format_results(engine, approved, limit)
    return dict(intent="similar_movies", source_movie=source,
                score_method="semantic_weighted",
                reply=(f"Here are movies similar to {row['title']}."
                       if result["count"] else "No matching similar movies were found."),
                **result)
