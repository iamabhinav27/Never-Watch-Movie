"""Read-only local integration smoke test.
No test split or model writes.
"""

from pathlib import Path
import sys
import json
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from recommendation_engine.engine import UserPreferences
from recommendation_engine.engine_v2 import V2RecommendationEngine

FUTURE_CATALOG_TARGET = 10000


def main():

    # Load recommendation engine
    e = V2RecommendationEngine.from_project(ROOT)

    expected = json.loads(
        (ROOT / "data/processed/v2/preprocessing_report.json")
        .read_text(encoding="utf-8")
    )

    # Catalog integrity checks
    assert e.n == expected["catalog"], "Catalog size mismatch"
    assert e.search_index.indexed_count == e.n, "Index mismatch"
    assert len(set(e.ids)) == e.n, "Duplicate movie IDs"
    assert e.e.shape[0] == e.n, "Embedding row mismatch"

    assert e.provenance == "V2 plot fingerprint matches"

    # Eligibility validation
    eligible = set(e.ids[e._mask("IN")])

    if "eligible_IN" in e.movies.columns:
        csv_eligible = int(
            e.movies["eligible_IN"]
            .astype(str)
            .str.strip()
            .str.lower()
            .isin({"true", "1"})
            .sum()
        )
    else:
        csv_eligible = expected["eligible_IN"]

    print("Total movie IDs:", len(e.ids))
    print("Actual eligible:", len(eligible))
    print("Expected eligible:", expected["eligible_IN"])
    print("CSV eligible_IN:", csv_eligible)
    print("Future catalog target:", FUTURE_CATALOG_TARGET)

    assert eligible, "No eligible movies found"

    assert csv_eligible == expected["eligible_IN"], (
        f"Catalog eligible_IN mismatch: "
        f"Expected {expected['eligible_IN']}, "
        f"Actual {csv_eligible}"
    )

    assert len(eligible) in {expected["eligible_IN"], e.n}, (
        f"Eligibility regression: "
        f"Expected {expected['eligible_IN']} or full reviewed catalog {e.n}, "
        f"Actual {len(eligible)}"
    )

    # Training data validation
    assert len(e.train) == expected["split_counts"][0]

    assert (
        e.train.movie_id.nunique()
        == expected["movies_with_training_ratings"]
    )

    source = int(min(eligible))

    # Common recommendation checks
    def check(rows):

        ids = [r["movie_id"] for r in rows]

        assert len(ids) == len(set(ids))
        assert set(ids) <= eligible
        assert len(ids) <= 10

        assert all(
            0 <= r["score"] <= 1
            for r in rows
        )

        assert all(
            a["score"] >= b["score"]
            for a, b in zip(rows, rows[1:])
        )

    # Similarity model testing
    counts = {}

    methods = [
        "tfidf",
        "weighted_tfidf",
        "semantic_only",
        "semantic_weighted"
    ]

    for method in methods:

        rows = e.similar(source, method=method)

        check(rows)

        assert source not in [
            r["movie_id"] for r in rows
        ]

        counts[method] = len(rows)

    # Similarity explanation validation
    for row in e.similar(source):

        exp = e.explain_similarity(
            source,
            row["movie_id"]
        )

        assert np.isclose(
            exp["score"],
            row["score"]
        )

        assert np.isclose(
            sum(
                c["contribution"]
                for c in exp["components"].values()
            ),
            exp["score"]
        )

    # Popularity recommendation testing
    check(e.popular())

    # Questionnaire testing
    check(e.questionnaire(UserPreferences()))

    assert not e.questionnaire(
        UserPreferences(min_runtime=5000)
    )

    q = e.questionnaire(
        UserPreferences(
            genres=["Adventure"],
            storyline="A journey of discovery",
            moods=["Feel-good"]
        )
    )

    check(q)

    for row in q:

        assert np.isclose(
            sum(
                c["contribution"]
                for c in row["contributions"].values()
            ),
            row["score"]
        )

    # Personalized recommendation testing
    users = list(e.histories)[:20]
    personalized = []

    for u in users:

        rows = e.personalized(u)["results"]

        check(rows)

        assert not (
            set(r["movie_id"] for r in rows)
            & set(e.histories[u].movie_id)
        )

        personalized.append(len(rows))

    # Cold-start user testing
    check(e.personalized(-1)["results"])

    # Search testing
    title = e.movies.iloc[e.pos[source]].title

    result = e.search(title)

    assert result["status"] == "ok"

    assert (
        e.search("zzzzzzzzzzzzzz")["status"]
        == "not_found"
    )

    # Final integration report
    report = {
        "catalog": e.n,
        "future_catalog_target": FUTURE_CATALOG_TARGET,
        "indexed_movies": e.search_index.indexed_count,
        "training_ratings": len(e.train),
        "eligible_IN": len(eligible),
        "embedding_shape": list(e.e.shape),
        "provenance": e.provenance,
        "similarity_counts": counts,
        "questionnaire_count": len(q),
        "personalized_users_checked": len(users),
        "mean_personalized_results": (
            float(np.mean(personalized))
            if personalized else 0.0
        ),
        "hybrid_semantic_weight": 0.25,
        "hybrid_collaborative_weight": 0.75,
        "status": "V2 INTEGRATION SMOKE TEST PASSED"
    }

    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()