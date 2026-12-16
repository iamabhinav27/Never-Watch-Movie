
import httpx
import time

BASE = "http://127.0.0.1:8001"

passed = 0
failed = 0

client = httpx.Client(timeout=60.0)



def test(name, method, path, expected=200,
         body=None, validator=None, headers=None):

    global passed, failed

    start = time.perf_counter()

    try:
        response = client.request(
            method,
            BASE + path,
            json=body,
            headers=headers
        )

        elapsed = (time.perf_counter() - start) * 1000

        assert response.status_code == expected, (
            f"Expected {expected}, got {response.status_code}"
        )

        if validator:
            assert validator(response), "Validation failed"

        content_type = response.headers.get("content-type", "")

        if "application/json" in content_type:
            result = response.json()
        else:
            result = response.text

        passed += 1

        print(
            f"[PASS] {name} | "
            f"HTTP {response.status_code} | "
            f"{elapsed:.2f} ms"
        )

        return result

    except Exception as exc:

        failed += 1

        print(f"[FAIL] {name} | {exc}")

        return None


def valid_recommendations(response):

    data = response.json()
    rows = data["results"]

    ids = [row["movie_id"] for row in rows]
    scores = [row["score"] for row in rows]

    return (
        len(rows) == data["count"]
        and 0 < len(rows) <= 10
        and len(ids) == len(set(ids))
        and all(0 <= score <= 1 for score in scores)
        and scores == sorted(scores, reverse=True)
    )


print("\nNEVER WATCH MOVIE - BACKEND TEST SUITE\n")

# Basic APIs

test("Homepage", "GET", "/")

test(
    "Health check",
    "GET",
    "/health",
    validator=lambda r: (
        r.json()["status"] == "healthy"
        and r.json()["embedding_shape"]
        == [r.json()["catalog_size"], 384]
    )
)

test(
    "Movie search",
    "GET",
    "/movies/search?q=Spider-Man",
    validator=lambda r: r.json()["count"] > 0
)

test(
    "Movie details",
    "GET",
    "/movies/557",
    validator=lambda r: r.json()["movie_id"] == 557
)

# Recommendation APIs

test(
    "Popular movies",
    "GET",
    "/recommend/popular?limit=10",
    validator=valid_recommendations
)

test(
    "Genre recommendations",
    "GET",
    "/recommend/genre?genre=Adventure",
    validator=valid_recommendations
)

test(
    "Similar movies",
    "GET",
    "/recommend/similar/557",
    validator=valid_recommendations
)

test(
    "Personalized recommendations",
    "GET",
    "/recommend/personalized/1",
    validator=valid_recommendations
)

test(
    "Questionnaire recommendations",
    "POST",
    "/recommend/questionnaire",
    body={
        "genres": ["Adventure"],
        "moods": ["Feel-good"],
        "storyline": "A journey of discovery",
        "limit": 10
    },
    validator=valid_recommendations
)

# Graph APIs

graph = test(
    "Graph generation",
    "GET",
    "/graph/557",
    validator=lambda r: (
        1 < len(r.json()["nodes"]) <= 18
        and 0 < len(r.json()["edges"]) <= 22
        and len({n["id"] for n in r.json()["nodes"]})
        == len(r.json()["nodes"])
    )
)

if graph:

    ids = [node["id"] for node in graph["nodes"]]

    source = next(i for i in ids if i != 557)

    test(
        "Graph expansion",
        "POST",
        f"/graph/expand/{source}",
        body={
            "seed_id": 557,
            "visible_ids": ids
        }
    )

    test(
        "Similarity explanation",
        "GET",
        f"/graph/explain?source_id=557&target_id={source}"
    )

else:
    failed += 2
    print("[FAIL] Graph expansion and explanation blocked")

# Error handling

test(
    "Invalid movie ID",
    "GET",
    "/movies/999999999",
    expected=404
)

test(
    "Invalid recommendation limit",
    "GET",
    "/recommend/popular?limit=-1",
    expected=422
)

test(
    "Invalid graph ID",
    "GET",
    "/graph/999999999",
    expected=404
)

test(
    "Frontend CORS",
    "GET",
    "/health",
    headers={
        "Origin": "http://localhost:5173"
    },
    validator=lambda r: (
        r.headers.get("access-control-allow-origin")
        == "http://localhost:5173"
    )
)

test(
    "CORS preflight",
    "OPTIONS",
    "/recommend/questionnaire",
    headers={
        "Origin": "http://localhost:5173",
        "Access-Control-Request-Method": "POST",
        "Access-Control-Request-Headers": "content-type"
    },
    validator=lambda r: (
        r.headers.get("access-control-allow-origin")
        == "http://localhost:5173"
    )
)

client.close()

# Final report

total = passed + failed

print("\n" + "=" * 50)
print("FINAL BACKEND TEST REPORT")
print("=" * 50)
print(f"Total tests : {total}")
print(f"Passed      : {passed}")
print(f"Failed      : {failed}")
print(f"Success rate: {passed / total * 100:.2f}%")
print("=" * 50)

if failed == 0:
    print("BACKEND INTEGRATION SMOKE TESTS PASSED")
else:
    print("BACKEND REQUIRES FIXES")
    raise SystemExit(1)
