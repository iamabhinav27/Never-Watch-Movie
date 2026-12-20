"""Bounded, temporary preferences for Nebula AI sessions."""
from collections import OrderedDict
from copy import deepcopy
from dataclasses import replace
from threading import Lock
from time import monotonic
from uuid import uuid4
import re

from recommendation_engine.chatbot.intent_parser import parse_preferences

TTL_SECONDS = 1800
MAX_SESSIONS = 256
_sessions = OrderedDict()
_lock = Lock()


def _prune(now):
    for key, (expires, _, _) in list(_sessions.items()):
        if expires <= now:
            del _sessions[key]


def load_preferences(session_id):
    with _lock:
        _prune(monotonic())
        entry = _sessions.get(session_id)
        return deepcopy(entry[1]) if entry else None


def load_recent_results(session_id):
    """Return the last ranked result snapshot for this session."""
    with _lock:
        _prune(monotonic())
        entry = _sessions.get(session_id)
        if not entry or entry[2] is None:
            return None
        snapshot = deepcopy(entry[2])
        snapshot["preferences"] = deepcopy(entry[1])
        return snapshot


def save_preferences(preferences, session_id=None, *, results=None, source_movie_id=None):
    with _lock:
        now = monotonic()
        _prune(now)
        key = session_id if session_id in _sessions else str(uuid4())
        snapshot = _sessions[key][2] if key in _sessions else None
        if results is not None:
            snapshot = {
                "results": [
                    {field: item[field] for field in ("movie_id", "score", "contributions")
                     if field in item}
                    for item in results[:10]
                ],
                "source_movie_id": source_movie_id,
            }
        _sessions[key] = (now + TTL_SECONDS, deepcopy(preferences), deepcopy(snapshot))
        _sessions.move_to_end(key)
        while len(_sessions) > MAX_SESSIONS:
            _sessions.popitem(last=False)
        return key


def refine_preferences(previous, message, options):
    """Refine supported filters while keeping the original semantic storyline."""
    new = parse_preferences(message, options)
    changes = {}
    for name in ("genres", "moods", "languages"):
        if getattr(new, name):
            changes[name] = getattr(new, name)
    if new.min_rating is not None:
        changes["min_rating"] = new.min_rating
    if new.min_year is not None or new.max_year is not None:
        changes.update(min_year=new.min_year, max_year=new.max_year)

    text = message.casefold()
    if re.search(
        r"\b(under|less than|at most|over|more than|at least|up to)\s+"
        r"(\d+(?:\.\d+)?|one|two|three)\s*(hours?|hrs?|minutes?|mins?)\b",
        text
    ):
        changes.update(min_runtime=new.min_runtime, max_runtime=new.max_runtime)
    elif re.search(r"\bshort(?:s| films?| movies?)?\b", text):
        changes["min_runtime"] = None
    if not changes:
        raise ValueError(
            "Specify a new genre, mood, language, runtime, year, or minimum rating "
            "to refine this search."
        )
    return replace(previous, **changes)
