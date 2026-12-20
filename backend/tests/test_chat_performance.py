"""Unit tests for bounded caching and timing, without local model downloads."""
from unittest import TestCase
from unittest.mock import patch
import io
import json
import numpy as np
import pandas as pd
from fastapi import FastAPI
from fastapi.testclient import TestClient
from backend.routers.chat import router
from recommendation_engine.engine import RecommendationEngine, UserPreferences
from recommendation_engine.chatbot import ollama_intent as ollama


class Encoder:
    def __init__(self):
        self.calls = 0

    def encode(self, text, **kwargs):
        self.calls += 1
        q = np.zeros(384, dtype=np.float32)
        q[0] = 1
        return q


def make_engine():
    movies = pd.DataFrame([
        dict(movie_id=mid, tmdb_id=mid, title=title, adult=adult, eligible_IN=not adult,
             certifications={"IN": ["U"]}, release_year=2003, runtime=100,
             genres=["animation"], keywords=[], directors=[], cast=[], mood_signals=["exciting"],
             overview="An adventure", original_language="en", weighted_rating=8.0, vote_average=8.0)
        for mid, title, adult in [(12, "Finding Nemo", False), (862, "Toy Story", False), (999, "Restricted title", True)]
    ])
    embeddings = np.zeros((3,384), dtype=np.float32)
    embeddings[:,0] = 1
    train = pd.DataFrame([dict(user_id=1, movie_id=12, rating=4.0)])
    return RecommendationEngine(movies, embeddings, train, encoder=Encoder())


def model_response():
    return io.BytesIO(json.dumps({"done": True, "response": json.dumps({
        "genres": ["animation"], "moods": ["exciting"]
    })}).encode())


class PerformanceTests(TestCase):
    def setUp(self):
        ollama._cache.clear()
        self.engine = make_engine()

    def test_semantic_cache_returns_equal_scores(self):
        a = self.engine._query("a story")
        b = self.engine._query("a story")
        np.testing.assert_array_equal(a,b)
        self.assertEqual(self.engine.encoder.calls,1)
        self.assertEqual(self.engine.semantic_cache_info()["hits"],1)
        self.engine._query("A story")
        self.assertEqual(self.engine.encoder.calls,2)

    def test_semantic_cache_bounded_and_expires(self):
        with patch("recommendation_engine.engine.monotonic", return_value=100):
            for i in range(130):
                self.engine._query(str(i))
        self.assertEqual(self.engine.semantic_cache_info()["entries"],128)
        with patch("recommendation_engine.engine.monotonic", return_value=1001):
            self.engine._query("129")
        self.assertEqual(self.engine.encoder.calls,131)
        self.assertEqual(self.engine.semantic_cache_info()["entries"],1)

    def test_ollama_cache_validated_and_copies_values(self):
        opts = self.engine.options
        with patch.object(ollama,"urlopen",side_effect=lambda *args, **kw:model_response()) as call:
            p, first = ollama.augment_preferences(UserPreferences(), "some story", opts)
            self.assertFalse(first["cache_hit"])
            p.genres.append("changed")
            q, second = ollama.augment_preferences(UserPreferences(), "some story", opts)
            self.assertTrue(second["cache_hit"])
            self.assertEqual(q.genres,["animation"])
            self.assertEqual(call.call_count,1)
            req = call.call_args.args[0]
            self.assertEqual(json.loads(req.data)["keep_alive"],"15m")

    def test_ollama_failure_not_cached(self):
        with patch.object(ollama,"urlopen",side_effect=[TimeoutError(),model_response()]) as call:
            _, first = ollama.augment_preferences(UserPreferences(),"story",self.engine.options)
            _, second = ollama.augment_preferences(UserPreferences(),"story",self.engine.options)
            self.assertEqual(first["status"],"fallback")
            self.assertEqual(second["status"],"applied")
            self.assertFalse(second["cache_hit"])
            self.assertEqual(call.call_count,2)

    def test_cache_never_overrides_explicit_filters(self):
        with patch.object(ollama,"urlopen",side_effect=lambda *args, **kw:model_response()):
            p, _ = ollama.augment_preferences(UserPreferences(genres=["comedy"],min_year=2016,max_runtime=119),
                                               "specific request",self.engine.options)
            self.assertEqual(p.genres,["comedy"])
            self.assertEqual(p.min_year,2016)
            self.assertEqual(p.max_runtime,119)

    def test_repeated_live_route_with_stub_models(self):
        app = FastAPI()
        app.state.engine = self.engine
        app.include_router(router)
        client = TestClient(app)
        with patch.object(ollama,"urlopen",side_effect=lambda *args, **kw:model_response()) as call:
            body = {"message":"An exciting animated adventure","limit":5}
            first = client.post("/chat/message",json=body)
            self.assertEqual(first.status_code,200,first.text)
            # Explicit genre and mood may skip inference; use a new prompt without explicit labels.
            body = {"message":"An adventure through distant worlds","limit":5}
            first = client.post("/chat/message",json=body).json()
            second = client.post("/chat/message",json=body).json()
        self.assertTrue(second["ai"]["cache_hit"])
        self.assertEqual(first["results"],second["results"])
        self.assertTrue(first["results"])
        self.assertNotIn(999,[row["movie_id"] for row in second["results"]])
        self.assertGreaterEqual(second["timings_ms"]["total_ms"],0)
        self.assertGreaterEqual(client.get("/chat/health").json()["semantic_cache"]["hits"],1)
