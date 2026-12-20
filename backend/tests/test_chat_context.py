"""Contextual recommendation regression tests without model downloads."""
import unittest
from unittest.mock import patch
import pandas as pd
from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.routers.chat import router
from recommendation_engine.chatbot.conversation import save_preferences
from recommendation_engine.engine import UserPreferences


class StubEngine:
    def __init__(self):
        self.movies = pd.DataFrame([
            dict(movie_id=12, title="Finding Nemo", release_year=2003, adult=False,
                 eligible_IN=True, certifications={"IN": ["U"]}, genres=["animation"], runtime=100, original_language="en", vote_average=8.0),
            dict(movie_id=862, title="Toy Story", release_year=1995, adult=False,
                 eligible_IN=True, certifications={"IN": ["U"]}, genres=["animation"], runtime=81, original_language="en", vote_average=8.0),
        ])
        self.pos = {12: 0, 862: 1}
        self.options = {"genres": {"animation"}, "moods": set(), "languages": {"en"}}
        self.calls = 0

    def search(self, title, **kwargs):
        return {"results": [{"movie_id": int(row.movie_id), "match_type": "exact"}
                            for row in self.movies.itertuples()
                            if row.title.casefold() == title.casefold()]}

    def questionnaire(self, preferences, **kwargs):
        self.calls += 1
        return [
            {"movie_id": 12, "score": .6, "contributions": {
                "genre": {"score": 1., "weight": .4, "contribution": .4},
                "quality": {"score": .5, "weight": .4, "contribution": .2}}},
            {"movie_id": 862, "score": .5, "contributions": {}},
        ]

    def explain_similarity(self, source, target, **kwargs):
        return {"source_id": source, "target_id": target, "score": .5,
                "components": {"plot": {"score": 1., "weight": .5, "contribution": .5}}}


class ContextTests(unittest.TestCase):
    def setUp(self):
        app = FastAPI()
        self.engine = app.state.engine = StubEngine()
        app.include_router(router)
        self.client = TestClient(app)

    def ask(self, message, session_id=None):
        response = self.client.post("/chat/message", json={
            "message": message, "session_id": session_id, "ai_assist": False})
        self.assertEqual(response.status_code, 200, response.text)
        return response.json()

    def test_why_uses_prior_score_and_does_not_rank_again(self):
        first = self.ask("animation")
        with patch("backend.routers.chat.augment_preferences", side_effect=AssertionError("No LLM needed")):
            answer = self.ask("why this movie", first["session_id"])
        self.assertEqual(answer["results"][0]["movie_id"], 12)
        self.assertIn("60.0%", answer["reply"])
        self.assertIn("40.0 points", answer["reply"])
        self.assertEqual(self.engine.calls, 1)
        second = self.ask("Why did you recommend Toy Story (1995)?", first["session_id"])
        self.assertEqual(second["results"][0]["movie_id"], 862)

    def test_no_context_or_unknown_title_does_not_search(self):
        self.assertEqual(self.ask("why this movie")["count"], 0)
        self.assertEqual(self.engine.calls, 0)
        first = self.ask("animation")
        self.assertEqual(self.ask("Why did you recommend unknown title?", first["session_id"])["count"], 0)
        self.assertEqual(self.engine.calls, 1)

    def test_eligibility_rechecked(self):
        first = self.ask("animation")
        self.engine.movies.loc[0, "adult"] = True
        answer = self.ask("Why did you recommend Finding Nemo?", first["session_id"])
        self.assertEqual(answer["count"], 0)
        self.assertNotIn("Finding Nemo", answer["reply"])

    def test_similar_movie_explanation(self):
        session = save_preferences(UserPreferences(), results=[{"movie_id": 862, "score": .5}], source_movie_id=12)
        answer = self.ask("why this movie", session)
        self.assertEqual(answer["explanation"]["source_id"], 12)
        self.assertEqual(answer["explanation"]["target_id"], 862)
        self.assertIn("Plot semantics", answer["reply"])

    def test_list_question_with_typo_and_variants(self):
        first = self.ask("animation")
        for question in (
            "why did you recomend these movies only",
            "why did you recommend these movies only",
            "Why only these movies?",
            "Why did you choose those films?",
            "Why only five movies?",
            "Explain the results",
        ):
            with self.subTest(question=question):
                with patch("backend.routers.chat.augment_preferences", side_effect=AssertionError("No LLM needed")):
                    response = self.client.post("/chat/message", json={
                        "message": question, "session_id": first["session_id"], "ai_assist": True})
                self.assertEqual(response.status_code, 200, response.text)
                answer = response.json()
                self.assertEqual(answer["intent"], "recommendation_explanation")
                self.assertEqual(answer["count"], 0)
                self.assertIn("Finding Nemo (60.0%", answer["reply"])
                self.assertIn("Toy Story (50.0%", answer["reply"])
                self.assertIn("request limit", answer["reply"])
        self.assertEqual(self.engine.calls, 1)

    def test_unknown_why_never_starts_new_search(self):
        first = self.ask("animation")
        answer = self.ask("Why was this list so short?", first["session_id"])
        self.assertEqual(answer["intent"], "recommendation_explanation")
        self.assertIn("Ask", answer["reply"])
        self.assertEqual(self.engine.calls, 1)

    def test_why_not_reports_verified_filter_and_preserves_context(self):
        session = save_preferences(UserPreferences(min_runtime=90), results=[{"movie_id": 12, "score": .6}])
        for question in ("Why did you not recommend Toy Story", "Why didn't you recommend Toy Story?",
                         "Why was Toy Story not recommended?"):
            answer = self.ask(question, session)
            self.assertIn("below the minimum of 90", answer["reply"])
            self.assertEqual(answer["count"], 0)
            self.assertEqual(answer["session_id"], session)
        self.assertEqual(self.ask("Why this movie?", session)["results"][0]["movie_id"], 12)
        self.assertEqual(self.engine.calls, 0)

    def test_why_not_already_included_or_unknown_reason(self):
        session = save_preferences(UserPreferences(), results=[{"movie_id": 12, "score": .6}])
        answer = self.ask("Why did you not recommend Finding Nemo", session)
        self.assertIn("actually included", answer["reply"])
        answer = self.ask("Why not Toy Story?", session)
        self.assertIn("does not establish which", answer["reply"])
        self.assertEqual(self.engine.calls, 0)

    def test_why_not_never_reveals_unapproved_details(self):
        session = save_preferences(UserPreferences(), results=[{"movie_id": 12, "score": .6}])
        self.engine.movies.loc[1, "adult"] = True
        answer = self.ask("Why not Toy Story?", session)
        self.assertNotIn("Toy Story", answer["reply"])
        self.assertEqual(answer["count"], 0)
        self.assertEqual(self.ask("Why not Finding Nemo?")["count"], 0)

    def test_new_search_replaces_snapshot(self):
        first = self.ask("animation")
        with patch.object(self.engine, "questionnaire", return_value=[]):
            self.ask("animation", first["session_id"])
        self.assertEqual(self.ask("why this movie", first["session_id"])["count"], 0)


if __name__ == "__main__":
    unittest.main()
