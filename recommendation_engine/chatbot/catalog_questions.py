"""Catalog-grounded conversational movie questions for Nebula AI."""

import math
import re

from backend.routers.movies import serialize_movie

from recommendation_engine.chatbot.movie_queries import (
    allowed_row,
    resolve_title
)

from recommendation_engine.chatbot.conversation import (
    load_recent_results
)

from recommendation_engine.eligibility import get_certificates


# ============================================================
# Conversation references
# ============================================================

PLURAL_REFERENCES = {
    "these movie",
    "these movies",
    "those movie",
    "those movies",
    "these films",
    "those films",
    "them",
    "all these movies",
    "all of them",
    "the recommended movies",
    "the previous movies",
    "these recommendations",
    "all these films"
}

SINGULAR_REFERENCES = {
    "it",
    "this",
    "that",
    "this movie",
    "that movie",
    "the movie",
    "this film",
    "that film"
}


# ============================================================
# Genre normalization
# ============================================================

GENRE_ALIASES = {
    "sci-fi": "science fiction",
    "sci fi": "science fiction",
    "scifi": "science fiction",
    "animated": "animation",
    "cartoon": "animation",
    "romantic": "romance",
    "funny": "comedy",
    "scary": "horror",
    "historical": "history",
    "musical": "music"
}

SUPPORTED_GENRES = {
    "action",
    "adventure",
    "animation",
    "comedy",
    "crime",
    "documentary",
    "drama",
    "family",
    "fantasy",
    "history",
    "horror",
    "music",
    "mystery",
    "romance",
    "science fiction",
    "thriller",
    "war",
    "western",
    "tv movie"
}


# ============================================================
# Response helpers
# ============================================================

def _reply(text):

    return {
        "intent": "catalog_question",
        "status": "ok",
        "reply": text,
        "count": 0,
        "results": []
    }


def _normalize(text):

    return re.sub(
        r"\s+",
        " ",
        str(text).casefold()
    ).strip()


def _normalize_title(text):

    return re.sub(
        r"[^\w]+",
        " ",
        _normalize(text)
    ).strip()


def _normalize_genre(genre):

    genre = _normalize(genre)

    return GENRE_ALIASES.get(genre, genre)


def _certificate_text(row):

    records = row.get("certifications")

    india = get_certificates(records, "IN")
    usa = get_certificates(records, "US")

    if india:

        return (
            "Indian certification: "
            + ", ".join(sorted(india))
        )

    if usa:

        return (
            "No Indian certification recorded. "
            "US certification: "
            + ", ".join(sorted(usa))
        )

    return "Regional certification information unavailable."


# ============================================================
# Conversation memory
# ============================================================

def _recent_rows(engine, session_id):

    if not session_id:
        return []

    snapshot = load_recent_results(session_id)

    if not snapshot:
        return []

    rows = []
    seen = set()

    for item in snapshot.get("results", []):

        try:

            movie_id = int(item["movie_id"])

        except (KeyError, TypeError, ValueError):

            continue

        if movie_id in seen:
            continue

        row = allowed_row(engine, movie_id)

        if row is not None:

            rows.append(row)
            seen.add(movie_id)

    return rows


def _resolve_movies(engine, title, session_id):

    title = title.strip(" \t?!.,\"'")
    reference = _normalize(title)

    if (
        reference in PLURAL_REFERENCES
        or reference in SINGULAR_REFERENCES
    ):

        rows = _recent_rows(engine, session_id)

        if not rows:

            return [], (
                "I don't have a recent movie list. "
                "Please specify the movie title."
            )

        if (
            reference in SINGULAR_REFERENCES
            and len(rows) != 1
        ):

            return [], (
                "Which movie do you mean? "
                "Please specify its title."
            )

        return rows, None

    row, error = resolve_title(engine, title)

    if error:

        return [], error

    if row is None:

        return [], "Movie information unavailable."

    return [row], None


def _find_context_movies(engine, message, session_id):

    normalized_message = _normalize_title(message)

    matches = []

    for row in _recent_rows(engine, session_id):

        title = _normalize_title(row.get("title", ""))

        if not title:
            continue

        pattern = (
            r"(?<!\w)"
            + re.escape(title)
            + r"(?!\w)"
        )

        if re.search(pattern, normalized_message):

            matches.append((len(title), row))

    if not matches:
        return []

    longest = max(length for length, _ in matches)

    return [
        row
        for length, row in matches
        if length == longest
    ]


# ============================================================
# Movie metadata helpers
# ============================================================

def _number(value):

    try:

        value = float(value)

        if math.isfinite(value):
            return value

    except (TypeError, ValueError):

        pass

    return None


def _rating(movie):

    rating = _number(movie.get("vote_average"))

    if rating is None or rating <= 0:

        return "Unavailable"

    return f"{rating:.1f}/10"


def _runtime(movie):

    runtime = _number(movie.get("runtime"))

    if runtime is None or runtime <= 0:

        return "Unavailable"

    minutes = int(runtime)

    hours, remaining = divmod(minutes, 60)

    if hours:

        return f"{hours}h {remaining}m"

    return f"{remaining} minutes"


def _name_list(values):

    if isinstance(values, str):

        return [values.strip()] if values.strip() else []

    if not isinstance(values, (list, tuple, set)):

        return []

    names = []

    for value in values:

        if isinstance(value, dict):

            value = value.get("name")

        if isinstance(value, str) and value.strip():

            names.append(value.strip())

    return names


def _names(values):

    names = _name_list(values)

    return (
        ", ".join(names[:5])
        if names
        else "Unavailable"
    )


def _language(movie):

    code = movie.get("original_language")

    languages = {
        "en": "English",
        "hi": "Hindi",
        "te": "Telugu",
        "ta": "Tamil",
        "ml": "Malayalam",
        "kn": "Kannada",
        "ja": "Japanese",
        "ko": "Korean",
        "fr": "French",
        "es": "Spanish",
        "bn": "Bengali",
        "mr": "Marathi",
        "zh": "Chinese"
    }

    if not code:

        return "Unavailable"

    return languages.get(str(code).lower(), str(code))


# ============================================================
# Direct movie answers
# ============================================================

def _answer(row, intent):

    movie = serialize_movie(row)

    title = movie.get("title") or "Movie"

    year = _number(movie.get("release_year"))

    year = int(year) if year is not None else "Unknown year"

    genres = _names(movie.get("genres"))

    overview = (
        movie.get("overview")
        or "Plot summary unavailable."
    )

    if intent == "family":

        return (
            f"{title} ({year}). "
            f"{_certificate_text(row)}. "
            "Family suitability depends on the viewers' "
            "ages and content preferences. "
            "Check the applicable certification before watching."
        )

    if intent == "rating":

        return (
            f"{title} has a catalog rating "
            f"of {_rating(movie)}."
        )

    if intent == "director":

        directors = (
            movie.get("directors")
            or movie.get("director")
        )

        return (
            f"{title} — Director: "
            f"{_names(directors)}."
        )

    if intent == "cast":

        return (
            f"{title} — Cast: "
            f"{_names(movie.get('cast'))}."
        )

    if intent == "runtime":

        return (
            f"{title} — Runtime: "
            f"{_runtime(movie)}."
        )

    if intent == "year":

        return (
            f"{title} — Release year: {year}."
        )

    if intent == "genre":

        return (
            f"{title} belongs to the following genres: "
            f"{genres}."
        )

    if intent == "language":

        return (
            f"{title} — Original language: "
            f"{_language(movie)}."
        )

    if intent == "plot":

        return f"{title} ({year}):\n\n{overview}"

    # General movie overview

    directors = (
        movie.get("directors")
        or movie.get("director")
    )

    return (
        f"{title} ({year})\n\n"
        f"Rating: {_rating(movie)}\n"
        f"Genres: {genres}\n"
        f"Runtime: {_runtime(movie)}\n"
        f"Language: {_language(movie)}\n"
        f"Director: {_names(directors)}\n"
        f"{_certificate_text(row)}\n\n"
        f"About the movie:\n{overview}\n\n"
        "Whether you enjoy it depends on your "
        "movie preferences."
    )


# ============================================================
# Genre-specific movie questions
# ============================================================

GENRE_PATTERNS = [

    r"can (?:i|we) watch (.+?) for (.+)",

    r"is (.+?) (?:a |an )?(.+?) (?:movie|film)",

    r"is (.+?) good for (.+)",

    r"does (.+?) belong to (?:the )?(.+?) genre",

    r"is (.+?) (?:a |an )?(.+?) genre",

    r"is (.+?) (?:a |an )?(.+)"
]


def _genre_answer(row, requested):

    movie = serialize_movie(row)

    title = movie.get("title") or "Movie"

    genres = _name_list(movie.get("genres"))

    normalized_genres = {
        _normalize_genre(genre)
        for genre in genres
    }

    actual_genres = ", ".join(genres)

    if not genres:

        return (
            f"Genre information for {title} "
            "is unavailable."
        )

    if requested in normalized_genres:

        return (
            f"Yes, {title} is classified as "
            f"{requested}. Its catalog genres "
            f"are {actual_genres}."
        )

    return (
        f"No, {title} is not classified as "
        f"{requested}. It belongs to the "
        f"following genres: {actual_genres}."
    )


def _genre_question(engine, text, session_id):

    for pattern in GENRE_PATTERNS:

        match = re.fullmatch(pattern, text, re.I)

        if not match:

            continue

        title = match.group(1).strip()

        requested = _normalize_genre(
            match.group(2)
        )

        if requested not in SUPPORTED_GENRES:

            continue

        rows, error = _resolve_movies(
            engine,
            title,
            session_id
        )

        if error:

            return _reply(error)

        answers = [
            _genre_answer(row, requested)
            for row in rows
        ]

        return _reply("\n\n".join(answers))

    return None


# ============================================================
# Natural-language question patterns
# ============================================================

PATTERNS = [

    # FAMILY AND AGE SUITABILITY

    (
        "family",
        r"how is (?:that movie |the movie |movie )?"
        r"(.+?)[?.,]?\s+can (?:i|we) watch it "
        r"with (?:my |the |our )?family"
    ),

    (
        "family",
        r"can (?:i|we) watch (.+?) "
        r"with (?:my |the |our )?family"
    ),

    (
        "family",
        r"is (.+?) (?:family friendly|family-friendly|"
        r"suitable for family viewing|"
        r"good for family viewing)"
    ),

    (
        "family",
        r"what is the (?:age rating|certification) of (.+)"
    ),

    (
        "family",
        r"is (.+?) suitable for (?:children|kids|family)"
    ),

    (
        "family",
        r"can (?:children|kids) watch (.+)"
    ),

    # DIRECTOR

    (
        "director",
        r"who directed (.+)"
    ),

    (
        "director",
        r"who is the director of (.+)"
    ),

    (
        "director",
        r"(?:the )?director of (.+)"
    ),

    # CAST

    (
        "cast",
        r"who (?:acted|stars|starred) in (.+)"
    ),

    (
        "cast",
        r"(?:what is |who is |who are )?"
        r"(?:the )?cast of (.+)"
    ),

    (
        "cast",
        r"who are the actors in (.+)"
    ),

    # RATING

    (
        "rating",
        r"what is the rating of (.+)"
    ),

    (
        "rating",
        r"what rating does (.+?) have"
    ),

    (
        "rating",
        r"rating of (.+)"
    ),

    (
        "rating",
        r"what is (.+?)(?:'s|s') rating"
    ),

    (
        "rating",
        r"how is (.+?) rated"
    ),

    (
        "rating",
        r"(.+?) rating"
    ),

    # RUNTIME

    (
        "runtime",
        r"how long is (.+)"
    ),

    (
        "runtime",
        r"(?:what is the )?(?:runtime|duration) of (.+)"
    ),

    (
        "runtime",
        r"(.+?) (?:runtime|duration)"
    ),

    # RELEASE YEAR

    (
        "year",
        r"when was (.+?) released"
    ),

    (
        "year",
        r"(?:what is the )?release year of (.+)"
    ),

    (
        "year",
        r"(.+?) release year"
    ),

    # LANGUAGE

    (
        "language",
        r"what language is (.+?) in"
    ),

    (
        "language",
        r"what is the (?:original )?language of (.+)"
    ),

    (
        "language",
        r"language of (.+)"
    ),

    # GENRE

    (
        "genre",
        r"what genre is (.+)"
    ),

    (
        "genre",
        r"(?:what is the )?genre of (.+)"
    ),

    (
        "genre",
        r"(.+?) genre"
    ),

    # PLOT

    (
        "plot",
        r"what is (.+?) about"
    ),

    (
        "plot",
        r"(?:explain|summarize) "
        r"(?:the )?(?:story|plot) of (.+)"
    ),

    (
        "plot",
        r"(?:story|plot|summary) of (.+)"
    ),

    (
        "plot",
        r"tell (?:me )?the story of (.+)"
    ),

    # GENERAL MOVIE INFORMATION

    (
        "details",
        r"tell (?:me )?about (.+?)"
        r"(?:[?.,]?\s+how is it)?"
    ),

    (
        "details",
        r"tell (?:me )?something about (.+)"
    ),

    (
        "details",
        r"how is (?:that movie |the movie |movie )?(.+)"
    ),

    (
        "details",
        r"(.+?)[?.,]?\s+how is it"
    ),

    (
        "details",
        r"is (.+?) (?:good|worth watching|a good movie)"
    ),

    (
        "details",
        r"should (?:i|we) watch (.+)"
    ),

    (
        "details",
        r"what do you think (?:about|of) (.+)"
    ),

    (
        "details",
        r"give (?:me )?(?:details|information) about (.+)"
    ),

    (
        "details",
        r"can (?:i|we) watch (.+)"
    ),

    (
        "details",
        r"review (?:the movie )?(.+)"
    )
]


# ============================================================
# Contextual intent detection
# ============================================================

def _detect_context_intent(text):

    text = _normalize(text)

    if re.search(
        r"\b(family|children|kids|certification|"
        r"age rating|family-friendly)\b",
        text
    ):

        return "family"

    if re.search(
        r"\b(director|directed)\b",
        text
    ):

        return "director"

    if re.search(
        r"\b(actor|actors|actress|cast|starred)\b",
        text
    ):

        return "cast"

    if re.search(
        r"\b(rating|rated)\b",
        text
    ):

        return "rating"

    if re.search(
        r"\b(runtime|duration|how long|minutes)\b",
        text
    ):

        return "runtime"

    if re.search(
        r"\b(released|release year)\b",
        text
    ):

        return "year"

    if re.search(
        r"\b(language)\b",
        text
    ):

        return "language"

    if re.search(
        r"\b(genre|genres)\b",
        text
    ):

        return "genre"

    if re.search(
        r"\b(plot|story|summary|about)\b",
        text
    ):

        return "plot"

    if re.search(
        r"\b(how is|good|worth watching|review|"
        r"tell me|should i watch|information|details)\b",
        text
    ):

        return "details"

    return None


# ============================================================
# Main catalog-question router
# ============================================================

def catalog_question(engine, message, session_id=None):

    if not isinstance(message, str):

        return None

    text = re.sub(
        r"\s+",
        " ",
        message.strip()
    ).rstrip("?!.").strip()

    if not text:

        return None

    # --------------------------------------------------------
    # 1. Leave recommendation and comparison requests
    #    to the existing specialized handlers.
    # --------------------------------------------------------

    if re.match(
        r"^(?:please\s+)?"
        r"(?:recommend|suggest|find|show me|compare)\b",
        text,
        re.I
    ):

        return None

    if re.match(
        r"^(?:movies|films)\s+(?:like|similar to)\b",
        text,
        re.I
    ):

        return None

    if re.match(
        r"^why\b",
        text,
        re.I
    ):

        return None

    # --------------------------------------------------------
    # 2. Handle specific genre questions before reranking
    # --------------------------------------------------------

    genre_result = _genre_question(
        engine,
        text,
        session_id
    )

    if genre_result is not None:

        return genre_result

    # --------------------------------------------------------
    # 3. Match direct catalog questions
    # --------------------------------------------------------

    for intent, pattern in PATTERNS:

        match = re.fullmatch(
            pattern,
            text,
            re.IGNORECASE
        )

        if not match:

            continue

        title = match.group(1).strip()

        rows, error = _resolve_movies(
            engine,
            title,
            session_id
        )

        if error:

            return _reply(error)

        answers = [
            _answer(row, intent)
            for row in rows
        ]

        return _reply("\n\n".join(answers))

    # --------------------------------------------------------
    # 4. Resolve movie titles from recent recommendations
    # --------------------------------------------------------

    question_like = re.match(
        r"^(?:how|what|who|when|where|which|tell|"
        r"is|can|does|did|was|would|should)\b",
        text,
        re.IGNORECASE
    )

    if not question_like:

        return None

    context_rows = _find_context_movies(
        engine,
        text,
        session_id
    )

    if context_rows:

        intent = _detect_context_intent(text)

        if intent:

            answers = [
                _answer(row, intent)
                for row in context_rows
            ]

            return _reply("\n\n".join(answers))

        titles = ", ".join(
            str(row.get("title", "Movie"))
            for row in context_rows
        )

        return _reply(
            f"I found {titles} in your recent results. "
            "Would you like to know its rating, story, "
            "cast, director, runtime, genre or certification?"
        )

    # --------------------------------------------------------
    # 5. Unsupported requests continue to existing handlers
    # --------------------------------------------------------

    return None