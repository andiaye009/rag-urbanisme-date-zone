"""Checks of the applicable rule and of the expected answers (run: python -m unittest -v)."""
import unittest
from datetime import date
from src.corpus import Corpus
from src.questions import build_questions
from src.strategies import allowed_chunks


class TestApplicable(unittest.TestCase):
    c = Corpus("data")

    def test_plan_in_force(self):
        self.assertEqual(self.c.plan_in_force(date(2015, 5, 31)), None)
        self.assertEqual(self.c.plan_in_force(date(2015, 6, 1)), "PLU_2015")
        self.assertEqual(self.c.plan_in_force(date(2022, 9, 14)), "PLU_2015")
        self.assertEqual(self.c.plan_in_force(date(2022, 9, 15)), "PLU_2022")

    def test_architect_threshold_boundary(self):
        # 28 Feb 2017 -> 170 m2 ; 1 Mar 2017 -> 150 m2 (decret 2016-1738)
        a = self.c.applicable("P01", date(2017, 2, 28)); b = self.c.applicable("P01", date(2017, 3, 1))
        self.assertIn("NAT:R431-2@2012-03-01", a); self.assertNotIn("NAT:R431-2@2017-03-01", a)
        self.assertIn("NAT:R431-2@2017-03-01", b); self.assertNotIn("NAT:R431-2@2012-03-01", b)

    def test_zone_change(self):
        # P03 is UB under PLU_2015 and UA under PLU_2022
        self.assertIn("LOC:PLU_2015:UB:hauteur", self.c.applicable("P03", date(2020, 3, 1)))
        self.assertIn("LOC:PLU_2022:UA:hauteur", self.c.applicable("P03", date(2023, 3, 1)))

    def test_S3_uses_today_zone(self):
        s3 = allowed_chunks("S3", self.c, "P03", date(2020, 3, 1), date(2026, 12, 1))
        self.assertIn("LOC:PLU_2015:UA:hauteur", s3)       # today's zone, wrong for 2020
        self.assertNotIn("LOC:PLU_2015:UB:hauteur", s3)

    def test_questions(self):
        qs = build_questions(self.c)
        self.assertEqual(len(qs), 36)
        for q in qs:
            exp = self.c.by_id[q["expected_ids"][0]]
            self.assertEqual(exp["value"], q["expected_value"])
            self.assertTrue(set(q["expected_ids"]) <= self.c.applicable(q["parcel"], date.fromisoformat(q["date"])))


if __name__ == "__main__":
    unittest.main()
