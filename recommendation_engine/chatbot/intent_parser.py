"""First-pass deterministic preference extraction for Nebula AI."""

import re
import math

from recommendation_engine.engine import UserPreferences


LANGUAGES = {
    "english": "en",
    "hindi": "hi",
    "telugu": "te",
    "tamil": "ta",
    "malayalam": "ml",
    "kannada": "kn",
    "japanese": "ja",
    "korean": "ko",
    "french": "fr",
    "spanish": "es",
    "bengali": "bn",
}

ALIASES = {
    "sci-fi": "science fiction",
    "sci fi": "science fiction",
    "animated": "animation",
    "romantic": "romance",
    "funny": "comedy",
}


def contains(text, word):
    return bool(
        re.search(
            r"(?<!\w)" + re.escape(word) + r"(?!\w)",
            text
        )
    )


def parse_preferences(message, options):

    text = message.casefold().strip()

    # Reject unsupported exclusion preferences
    if re.search(
        r"\b(no|not|without|avoid|except|excluding|don't|dont)\b",
        text
    ):
        raise ValueError(
            "Exclusion preferences are not supported yet. "
            "Tell me what you would like to watch instead."
        )

    # Normalize genre aliases
    normalized = text

    for alias, target in ALIASES.items():
        normalized = re.sub(
            r"(?<!\w)" + re.escape(alias) + r"(?!\w)",
            target,
            normalized
        )

    # Extract genres
    genres = sorted(
        g for g in options["genres"]
        if contains(normalized, g)
    )

    # Extract moods
    moods = sorted(
        m for m in options["moods"]
        if contains(text, m)
    )

    # Extract languages
    languages = sorted({
        code
        for name, code in LANGUAGES.items()
        if contains(text, name)
        and code in options["languages"]
    })

    # Extract runtime preferences
    duration = re.search(
        r"\b(under|less than|at most|over|more than|at least|up to)\s+"
        r"(\d+(?:\.\d+)?|one|two|three)\s*"
        r"(hours?|hrs?|minutes?|mins?)\b",
        text
    )

    minimum = None
    maximum = None

    if duration:

        comparison, number, unit = duration.groups()

        words = {
            "one": 1,
            "two": 2,
            "three": 3
        }

        value = float(
            words[number] if number in words else number
        )

        minutes = value * 60 if unit.startswith("h") else value

        if comparison in {"under", "less than"}:
            maximum = math.ceil(minutes) - 1

        elif comparison in {"at most", "up to"}:
            maximum = math.floor(minutes)

        elif comparison in {"over", "more than"}:
            minimum = math.floor(minutes) + 1

        else:
            minimum = math.ceil(minutes)

    # Default minimum runtime for feature-length discovery
    if minimum is None and not re.search(
        r"\bshort(?:s| films?| movies?)?\b",
        text
    ):
        if maximum is None or maximum >= 60:
            minimum = 60

    # Extract release year preferences
    min_year = None
    max_year = None

    year = re.search(
        r"\b(after|since|before|until|in)\s+((?:19|20)\d{2})\b",
        text
    )

    if year:

        comparison, number = year.groups()
        number = int(number)

        if comparison == "after":
            min_year = number + 1

        elif comparison == "since":
            min_year = number

        elif comparison == "before":
            max_year = number - 1

        elif comparison == "until":
            max_year = number

        else:
            min_year = number
            max_year = number

    # Extract minimum movie rating
    rating = re.search(
        r"\b(?:rating|rated)\s*(?:of\s+)?"
        r"(?:at least\s+|minimum\s+|>=\s*)?"
        r"(\d+(?:\.\d+)?)\s*(?:/\s*10)?\b",
        text
    )

    min_rating = float(rating.group(1)) if rating else None

    if min_rating is not None and not 0 <= min_rating <= 10:
        raise ValueError(
            "Please specify a rating between 0 and 10."
        )

    # Return structured preferences to the ML engine
    return UserPreferences(
        genres=genres,
        moods=moods,
        languages=languages,
        storyline=message,
        min_runtime=minimum,
        max_runtime=maximum,
        min_year=min_year,
        max_year=max_year,
        min_rating=min_rating
    )