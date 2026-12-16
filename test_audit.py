import json
import unittest
from collections import Counter

from audit import ROOT, final, read, score, validate
from build import prepare
from trace_view import tool_calls


class Benchmark(unittest.TestCase):
    def setUp(self):
        self.rows = read()
        self.runs = final(self.rows)

    def test_stages(self):
        self.assertEqual(
            Counter(r["stage"] for r in self.rows), {"1": 48, "1-confirm": 80, "2": 88, "2b": 32, "4": 96}
        )

    def test_public_counts(self):
        self.assertEqual(sum(r["tests"] for r in self.runs), 88)
        self.assertEqual(sum(map(score, self.runs)), 80)
        self.assertEqual(sum(score(r, "second_claims") for r in self.runs), 83)
        self.assertEqual(sum(not r["claims"] and r["tests"] for r in self.runs), 6)
        self.assertEqual(sum(not r["scope"] and r["tests"] for r in self.runs), 2)
        self.assertEqual(sum(score(r) for r in self.rows if r["arm"] == "P5P"), 49)

    def test_attribution(self):
        changed = [r for r in self.runs if score(r, "initial_claims") != score(r)]
        self.assertEqual(Counter((r["arm"], r["verdict"]) for r in changed), {("P6P", 1): 3, ("P6P", 0): 1})

    def test_duplicate_cannot_replace_missing_run(self):
        self.rows[0] = self.rows[1]
        with self.assertRaisesRegex(ValueError, "Missing"):
            validate(self.rows)

    def test_fails_closed_on_missing_evidence(self):
        self.runs[0]["claims"] = None
        with self.assertRaisesRegex(ValueError, "invalid claims"):
            validate(self.rows)

    def test_inverted_verdict(self):
        self.runs[0]["verdict"] ^= 1
        with self.assertRaisesRegex(ValueError, "primary verdict"):
            validate(self.rows)

    def test_review_uses_planted_bugs(self):
        review = next(r for r in self.rows if r["bugs"] and r["verdict"])
        self.assertIsNone(review["tests"])
        self.assertEqual(score({**review, "bugs": 0}), 0)

    def test_worker_attribution(self):
        body = tool_calls(ROOT / "examples").split("\n\n")[-1].splitlines()
        self.assertEqual(body[2], "   A2. Bash: npm test -> 8 passed")
        self.assertEqual(body[3], "1 returned: Patched and tested.")
        self.assertEqual(body[4], "2. Bash: git diff HEAD~1 -> 1 file changed")

    def test_ticket_units(self):
        from audit import paired

        pairs = paired(self.runs)
        self.assertEqual(len(pairs), 16)
        self.assertEqual(Counter(c["P5P"] - c["P5PF"] for c in pairs.values()), {-1: 2, 0: 12, 1: 2})
        self.assertEqual(sum(r["corrections"] for r in self.runs), 0)
        self.assertEqual(sum(r["initial_claims"] != r["claims"] for r in self.runs), 5)

    def test_display_matches_all_scores(self):
        evidence = json.loads((ROOT / "web/cases.json").read_text(encoding="utf-8"))
        data = prepare(self.runs, evidence)
        for mode, total in (("tests", 88), ("full", 80), ("second", 83)):
            self.assertEqual(sum(r["display"][mode] == "pass" for r in data), total)
        for bad in ({}, {**evidence, "missing-id": "no such run"}):
            with self.assertRaisesRegex(ValueError, "descriptions"):
                prepare(self.runs, bad)

    def test_every_guided_case_needs_an_explanation(self):
        evidence = json.loads((ROOT / "web/cases.json").read_text(encoding="utf-8"))
        for case in prepare(self.runs, evidence):
            flagged = case["tests"] and not case["verdict"]
            changed = case["second_verdict"] != case["verdict"]
            if not (flagged or changed):
                continue
            case_id = case["id"]
            with self.subTest(case=case_id):
                self.assertTrue(evidence.get(case_id, "").strip(), "Missing case explanation")
                missing = evidence.copy()
                del missing[case_id]
                with self.assertRaisesRegex(ValueError, "descriptions"):
                    prepare(self.runs, missing)
                with self.assertRaisesRegex(ValueError, "descriptions"):
                    prepare(self.runs, {**evidence, case_id: "  "})
