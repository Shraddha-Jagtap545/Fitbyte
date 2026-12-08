import unittest
from datetime import date

from app import app
from scoring import ValidationError, recommend, score_opportunity

TODAY = date(2026, 1, 1)
ATHLETE = {"sport": "Cricket", "level": "intermediate", "city": "Pune", "age": 19}


def opp(**kw):
    base = {"id": "o1", "sport": "Cricket", "level": "intermediate", "city": "Pune", "date": "2026-01-10"}
    base.update(kw)
    return base


class ScoringTests(unittest.TestCase):
    def test_perfect_match_scores_high(self):
        score, reasons = score_opportunity(ATHLETE, opp(age_min=16, age_max=23), TODAY)
        self.assertEqual(score, 100.0)
        self.assertIn("In your city (Pune)", reasons)

    def test_different_sport_is_excluded(self):
        self.assertIsNone(score_opportunity(ATHLETE, opp(sport="Football"), TODAY))

    def test_sport_and_city_are_case_insensitive(self):
        score, _ = score_opportunity(ATHLETE, opp(sport=" cricket ", city="PUNE"), TODAY)
        self.assertGreater(score, 90)

    def test_past_opportunity_is_excluded(self):
        self.assertIsNone(score_opportunity(ATHLETE, opp(date="2025-12-31"), TODAY))

    def test_today_is_still_valid(self):
        self.assertIsNotNone(score_opportunity(ATHLETE, opp(date="2026-01-01"), TODAY))

    def test_age_outside_range_is_excluded(self):
        self.assertIsNone(score_opportunity(ATHLETE, opp(age_min=20, age_max=25), TODAY))
        self.assertIsNone(score_opportunity(ATHLETE, opp(age_min=10, age_max=18), TODAY))

    def test_unknown_age_is_not_excluded(self):
        athlete = {k: v for k, v in ATHLETE.items() if k != "age"}
        self.assertIsNotNone(score_opportunity(athlete, opp(age_min=20, age_max=25), TODAY))

    def test_closer_level_scores_higher(self):
        same, _ = score_opportunity(ATHLETE, opp(level="intermediate"), TODAY)
        near, _ = score_opportunity(ATHLETE, opp(level="advanced"), TODAY)
        far, _ = score_opportunity(ATHLETE, opp(level="professional"), TODAY)
        self.assertGreater(same, near)
        self.assertGreater(near, far)

    def test_same_city_beats_other_city_and_online_is_in_between(self):
        same, _ = score_opportunity(ATHLETE, opp(city="Pune"), TODAY)
        online, _ = score_opportunity(ATHLETE, opp(city="online"), TODAY)
        other, _ = score_opportunity(ATHLETE, opp(city="Delhi"), TODAY)
        self.assertGreater(same, online)
        self.assertGreater(online, other)

    def test_sooner_scores_higher(self):
        soon, _ = score_opportunity(ATHLETE, opp(date="2026-01-05"), TODAY)
        later, _ = score_opportunity(ATHLETE, opp(date="2026-06-01"), TODAY)
        self.assertGreater(soon, later)

    def test_invalid_data_raises_clear_errors(self):
        with self.assertRaises(ValidationError):
            score_opportunity(ATHLETE, opp(level="expert"), TODAY)
        with self.assertRaises(ValidationError):
            score_opportunity(ATHLETE, opp(date="10/01/2026"), TODAY)
        with self.assertRaises(ValidationError):
            score_opportunity({"sport": "Cricket"}, opp(), TODAY)
        with self.assertRaises(ValidationError):
            score_opportunity(ATHLETE, {"id": "x", "sport": "Cricket"}, TODAY)


class ReasonTests(unittest.TestCase):
    def test_reason_wording(self):
        _, near = score_opportunity(ATHLETE, opp(level="advanced"), TODAY)
        _, far = score_opportunity(ATHLETE, opp(level="professional"), TODAY)
        self.assertTrue(any(r.startswith("Close to your level") for r in near))
        self.assertTrue(any(r.startswith("Different level") for r in far))
        _, soon = score_opportunity(ATHLETE, opp(date="2026-01-04"), TODAY)
        _, later = score_opportunity(ATHLETE, opp(date="2026-07-01"), TODAY)
        self.assertIn("Soon: in 3 days", soon)
        self.assertIn("In about 6 months", later)


class RecommendTests(unittest.TestCase):
    def test_sorted_best_first_and_limit_applied(self):
        opps = [opp(id="far", city="Delhi"), opp(id="best"), opp(id="mid", level="advanced")]
        result = recommend(ATHLETE, opps, limit=2, today=TODAY)
        self.assertEqual([r["id"] for r in result], ["best", "mid"])

    def test_applied_opportunities_are_hidden(self):
        result = recommend(ATHLETE, [opp(id="a"), opp(id="b")], applied_ids=["a"], today=TODAY)
        self.assertEqual([r["id"] for r in result], ["b"])

    def test_ties_are_broken_by_date_then_id(self):
        opps = [opp(id="b", date="2026-01-10"), opp(id="a", date="2026-01-10")]
        result = recommend(ATHLETE, opps, today=TODAY)
        self.assertEqual([r["id"] for r in result], ["a", "b"])

    def test_no_matches_gives_empty_list(self):
        self.assertEqual(recommend(ATHLETE, [opp(sport="Hockey")], today=TODAY), [])

    def test_opportunities_must_be_a_list(self):
        with self.assertRaises(ValidationError):
            recommend(ATHLETE, "nope", today=TODAY)


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()
        far = "2099-01-10"
        self.body = {"athlete": ATHLETE, "opportunities": [opp(id="x", date=far), opp(id="y", sport="Football", date=far)]}

    def test_health(self):
        self.assertEqual(self.client.get("/health").get_json(), {"status": "ok"})

    def test_recommend_ok(self):
        res = self.client.post("/recommend", json=self.body)
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertEqual(data["count"], 1)
        self.assertEqual(data["recommendations"][0]["id"], "x")
        self.assertTrue(data["recommendations"][0]["reasons"])

    def test_bad_requests_return_400_with_message(self):
        self.assertEqual(self.client.post("/recommend", data="not json").status_code, 400)
        self.assertEqual(self.client.post("/recommend", json={"athlete": ATHLETE}).status_code, 400)
        bad_limit = dict(self.body, limit=0)
        self.assertEqual(self.client.post("/recommend", json=bad_limit).status_code, 400)
        bad_level = {"athlete": dict(ATHLETE, level="legend"), "opportunities": self.body["opportunities"]}
        res = self.client.post("/recommend", json=bad_level)
        self.assertEqual(res.status_code, 400)
        self.assertIn("level", res.get_json()["error"])


if __name__ == "__main__":
    unittest.main()
