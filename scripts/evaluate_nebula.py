"""Evaluate Nebula AI against the running local backend and validated catalog.

Run from the project root: python scripts/evaluate_nebula.py
This does NOT change the catalog, models, server, eligibility policy, or Git history.
"""
from __future__ import annotations

import csv
import json
import math
import statistics
import sys
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from recommendation_engine.eligibility import is_movie_eligible

BASE = "http://127.0.0.1:8001"
OUTPUT = ROOT / "outputs" / "nebula_eval"
CATALOG = ROOT / "data" / "processed" / "v2" / "movies_cleaned.csv"
CASES = []
REVIEW = []
LATENCIES = []
ELIGIBLE_IDS = set()


def http(path, body=None):
    started = time.perf_counter()
    data = None if body is None else json.dumps(body).encode()
    request = Request(BASE + path, data=data, headers={"Content-Type": "application/json"})
    try:
        with urlopen(request, timeout=120) as response:
            status, raw = response.status, response.read()
    except HTTPError as exc:
        status, raw = exc.code, exc.read()
    elapsed = round((time.perf_counter() - started) * 1000, 2)
    return status, json.loads(raw), elapsed


def chat(message, **extra):
    body = {"message": message, "limit": 5, "ai_assist": False, **extra}
    status, result, elapsed = http("/chat/message", body)
    if status == 200:
        assert isinstance(result.get("results"), list), "Response does not contain results"
        assert result.get("count") == len(result["results"]), "Count mismatch"
        assert len(result["results"]) <= body["limit"], "Response exceeds limit"
        ids = [int(row["movie_id"]) for row in result["results"]]
        assert len(ids) == len(set(ids)), "Duplicate results"
        assert all(i in ELIGIBLE_IDS for i in ids), "Unapproved result ID"
        source = result.get("source_movie")
        if source:
            assert int(source["movie_id"]) in ELIGIBLE_IDS, "Unapproved source ID"
        for row in result["results"]:
            if "score" in row:
                assert math.isfinite(row["score"]) and 0 <= row["score"] <= 1.000001, "Invalid score"
                contrib = row.get("contributions")
                if contrib:
                    assert math.isclose(sum(v["contribution"] for v in contrib.values()), row["score"], abs_tol=1e-5), "Contribution sum mismatch"
        timing = result.get("timings_ms")
        assert timing and all(math.isfinite(v) and v >= 0 for v in timing.values()), "Missing or invalid timings"
        LATENCIES.append({"message": message, "elapsed_ms": elapsed, **timing,
                          "ai_status": result.get("ai", {}).get("status"),
                          "cache_hit": result.get("ai", {}).get("cache_hit")})
    return status, result


def ok(message, **extra):
    status, result = chat(message, **extra)
    assert status == 200, f"HTTP {status}: {result.get('detail')}"
    return result


def check(name, group, fn):
    try:
        detail = fn() or ""
        outcome = "PASS"
    except AssertionError as exc:
        outcome, detail = "FAIL", str(exc)
    except (URLError, TimeoutError, ValueError, KeyError, TypeError) as exc:
        outcome, detail = "ERROR", f"{type(exc).__name__}: {exc}"
    CASES.append({"name": name, "group": group, "status": outcome, "detail": str(detail)})
    print(f"[{outcome}] {group}: {name}" + (f" -- {detail}" if detail else ""), flush=True)


def constraints(message, expected):
    result = ok(message)
    prefs = result["preferences"]
    for key, value in expected.items():
        assert prefs.get(key) == value, f"{key}: expected {value!r}, got {prefs.get(key)!r}"
    for movie in result["results"]:
        for field, low, high in (
            ("runtime", prefs["min_runtime"], prefs["max_runtime"]),
            ("release_year", prefs["min_year"], prefs["max_year"]),
            ("vote_average", prefs["min_rating"], None),
        ):
            if low is not None:
                assert movie.get(field) is not None and movie[field] >= low, f"Movie violates {field} minimum"
            if high is not None:
                assert movie.get(field) is not None and movie[field] <= high, f"Movie violates {field} maximum"
        if prefs["languages"]:
            assert movie["original_language"] in prefs["languages"], "Movie violates language filter"
        if prefs["genres"]:
            assert set(g.casefold() for g in movie["genres"]) & set(prefs["genres"]), "No genre overlap"
    return f"Parsed filters correct; {len(result['results'])} returned movies checked"


def inference(message, field, expected):
    result = ok(message, ai_assist=True)
    info = result["ai"]
    actual = set(result["preferences"].get(field, []))
    for rank, movie in enumerate(result["results"], 1):
        REVIEW.append({"prompt": message, "rank": rank, "movie_id": movie["movie_id"],
                       "title": movie["title"], "score": movie.get("score"),
                       "relevance_0_1_2": "", "notes": ""})
    assert info["status"] == "applied", f"Inference status: {info['status']}"
    assert actual & set(expected), f"Expected one of {expected}; received {sorted(actual)}"
    return f"Expected one of {expected}, received {sorted(actual)}; {result['count']} recommendations"


def expect_error(message, status_code, **extra):
    status, _ = chat(message, **extra)
    assert status == status_code, f"Expected HTTP {status_code}, got {status}"


def assert_intent(message, intent, **extra):
    result = ok(message, **extra)
    assert result.get("intent") == intent, f"Expected {intent}, got {result.get('intent')}"
    return result


def context_checks():
    first = assert_intent("Movies like Finding Nemo", "similar_movies")
    assert first["count"] > 0, "No initial results"
    session = first["session_id"]
    top = first["results"][0]
    def why_first():
        answer = assert_intent("Why this movie?", "recommendation_explanation", session_id=session)
        assert answer["results"][0]["movie_id"] == top["movie_id"], "Wrong context"
        assert answer["results"][0]["score"] == top["score"], "Changed original score"
        assert answer["timings_ms"]["ollama_ms"] == 0, "Unnecessary LLM call"
    def why_list():
        answer = assert_intent("why did you recomend these movies only", "recommendation_explanation", session_id=session)
        assert answer["count"] == 0 and top["title"] in answer["reply"], "Incorrect list explanation"
    def why_not():
        answer = assert_intent("Why did you not recommend Finding Nemo?", "recommendation_explanation", session_id=session)
        assert "reference movie" in answer["reply"].lower(), "Reference exclusion not explained"
        assert answer["count"] == 0
    def isolate():
        answer = assert_intent("Why this movie?", "recommendation_explanation")
        assert answer["count"] == 0 and answer["session_id"] is None, "Context leaked"
    for name, fn in (("Previous result score", why_first), ("Typo and entire list", why_list),
                     ("Why-not reference title", why_not), ("Session isolation", isolate)):
        check(name, "Context", fn)


def refine():
    first = ok("English animation movie")
    answer = ok("Under two hours", session_id=first["session_id"], follow_up=True)
    assert answer["preferences"]["genres"] == ["animation"]
    assert answer["preferences"]["languages"] == ["en"]
    assert answer["preferences"]["max_runtime"] == 119
    assert answer["session_id"] == first["session_id"]
    assert all(movie["runtime"] <= 119 for movie in answer["results"])


def cache():
    prompt = "A spaceship discovers a new world beyond the stars"
    a = ok(prompt, ai_assist=True)
    b = ok(prompt, ai_assist=True)
    assert a["ai"]["status"] == "applied", f"First inference: {a['ai']['status']}"
    assert b["ai"]["cache_hit"] is True, "No cache hit"
    assert a["results"] == b["results"], "Repeated results differ"
    return f"First {a['timings_ms']['total_ms']} ms; repeat {b['timings_ms']['total_ms']} ms"


def compare():
    result = assert_intent("Compare Finding Nemo vs Toy Story", "comparison")
    assert {m["movie_id"] for m in result["results"]} == {12,862}, "Unexpected comparison titles"
    e = result["explanation"]
    assert math.isclose(sum(v["contribution"] for v in e["components"].values()),e["score"],abs_tol=1e-5), "Explanation sum mismatch"


def main():
    global ELIGIBLE_IDS
    if not CATALOG.is_file():
        sys.exit(f"Catalog not found: {CATALOG}")
    with CATALOG.open(encoding="utf-8-sig", newline="") as f:
        ELIGIBLE_IDS = {int(row["movie_id"]) for row in csv.DictReader(f)
                        if row["eligible_IN"].strip().lower() in {"1","true"}
                        and is_movie_eligible(row,"IN")}
    if not ELIGIBLE_IDS:
        sys.exit("No approved catalog IDs found; evaluation aborted.")
    try:
        status, health, _ = http("/health")
        assert status == 200 and health["status"] == "healthy"
        status, chat_health, _ = http("/chat/health")
        assert status == 200 and chat_health["status"] == "ready"
    except Exception as exc:
        sys.exit(f"Start the local backend first: {exc}")
    print(f"Approved catalog IDs for evaluation: {len(ELIGIBLE_IDS)}")
    cases = [
        ("English sci-fi movie under two hours after 2015 rated 7.5", {"genres":["science fiction"],"languages":["en"],"max_runtime":119,"min_year":2016,"min_rating":7.5}),
        ("Hindi comedy at most 120 minutes since 2000", {"genres":["comedy"],"languages":["hi"],"max_runtime":120,"min_year":2000}),
        ("Animation before 2010", {"genres":["animation"],"max_year":2009}),
        ("Adventure in 2003", {"genres":["adventure"],"min_year":2003,"max_year":2003}),
        ("English short movie under 45 minutes", {"languages":["en"],"min_runtime":None,"max_runtime":44}),
        ("Comedy over one hour", {"genres":["comedy"],"min_runtime":61}),
        ("Animation rated at least 8", {"genres":["animation"],"min_rating":8}),
    ]
    for message, expected in cases:
        check(message,"Filters",lambda m=message,e=expected:constraints(m,e))
    check("Empty message rejected", "Validation", lambda: expect_error("",422))
    check("Invalid limit rejected", "Validation", lambda: expect_error("Animation",422,limit=11))
    check("Impossible rating rejected", "Validation", lambda: expect_error("Animation rated 12",400))
    check("Unsupported exclusion clarified", "Validation", lambda: expect_error("Comedy without romance",400))
    check("Missing follow-up session", "Validation", lambda: expect_error("Under two hours",410,follow_up=True))
    for message, field, expected in [
        ("Robots explore distant planets in the far future", "genres", ["science fiction"]),
        ("Two clumsy friends cause hilarious misunderstandings", "genres", ["comedy"]),
        ("Two people slowly fall in love despite their differences", "genres", ["romance"]),
        ("An archaeologist travels across the world to discover a hidden temple", "genres", ["adventure"]),
        ("An uplifting story of friends helping each other overcome challenges", "moods", ["feel-good","inspirational"]),
        ("A puzzling mystery full of unexpected discoveries and secrets", "moods", ["suspenseful","thought-provoking"]),
    ]:
        check(message,"Inference",lambda m=message,f=field,e=expected:inference(m,f,e))
    check("Exact movie details","Catalog",lambda: assert_intent("Tell me about Finding Nemo","movie_details") and "")
    check("Comparison score consistency","Catalog",compare)
    check("Unknown title does not hallucinate","Catalog",lambda: assert_intent("Tell me about Zzxq Nonexistent Movie 9999","clarification") and "")
    check("Refinement preserves previous preferences","Context",refine)
    try:
        context_checks()
    except (AssertionError, URLError, ValueError, KeyError) as exc:
        for name in ("Previous result score","Typo and entire list","Why-not reference title","Session isolation"):
            CASES.append({"name":name,"group":"Context","status":"ERROR","detail":f"Context setup failed: {exc}"})
    check("Repeat inference cache and result parity","Performance",cache)
    OUTPUT.mkdir(parents=True,exist_ok=True)
    passed = sum(c["status"]=="PASS" for c in CASES)
    report = {"health":health,"approved_catalog_ids":len(ELIGIBLE_IDS),"passed":passed,"total":len(CASES),
              "cases":CASES,"latencies":LATENCIES,
              "note":"Inference is a small gold-label hit-rate test, not general model accuracy. Empty result sets verify parsing only. Human relevance ratings are separate."}
    (OUTPUT/"evaluation.json").write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding="utf-8")
    with (OUTPUT/"relevance_review.csv").open("w",encoding="utf-8-sig",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=["prompt","rank","movie_id","title","score","relevance_0_1_2","notes"])
        writer.writeheader()
        writer.writerows(REVIEW)
    print(f"\nChecks passed: {passed}/{len(CASES)}")
    for group in dict.fromkeys(c["group"] for c in CASES):
        subset=[c for c in CASES if c["group"]==group]
        print(f"{group}: {sum(c['status']=='PASS' for c in subset)}/{len(subset)}")
    if LATENCIES:
        print(f"Median measured client latency (mixed workloads): {statistics.median(l['elapsed_ms'] for l in LATENCIES):.2f} ms")
    print(f"Reports: {OUTPUT}")
    return 0 if passed==len(CASES) else 1


if __name__ == "__main__":
    raise SystemExit(main())
