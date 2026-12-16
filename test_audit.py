import json
import re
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

    def test_both_case_verdicts_are_visible_without_a_vote(self):
        from xml.etree import ElementTree

        from build import report
        from costs import estimate, load_usage

        page = report(estimate(self.rows, load_usage()))
        case_section = page.split('<section id="review"', 1)[1].split("</section>", 1)[0]
        examples = [
            ElementTree.fromstring(block)
            for block in re.findall(r"<article\b.*?</article>", case_section, re.DOTALL)
        ]
        flagged = {
            run["id"]: run
            for run in prepare(self.runs, json.loads((ROOT / "web/cases.json").read_text(encoding="utf-8")))
            if run["tests"] and not run["verdict"]
        }
        self.assertEqual(len(examples), 8)
        self.assertEqual({example.get("data-case") for example in examples}, set(flagged))
        self.assertNotIn("hidden", examples[0].attrib)
        for example in examples:
            run = flagged[example.get("data-case")]
            for rule in ("verdict", "second_verdict"):
                item = example.find(f".//div[@data-score='{rule}']")
                self.assertIsNotNone(item)
                self.assertNotIn("hidden", item.attrib)
                self.assertEqual(item.findtext("strong"), "Pass" if run[rule] else "Fail")
                self.assertTrue(item.findtext("p", "").strip())

    def test_scoring_controls_show_all_three_totals_before_selection(self):
        from build import report
        from costs import estimate, load_usage

        page = report(estimate(self.rows, load_usage()))
        controls = re.findall(r'<button data-mode="(\w+)"[^>]*>(.*?)</button>', page, re.DOTALL)
        expected = {
            "tests": sum(r["tests"] for r in self.runs),
            "full": sum(map(score, self.runs)),
            "second": sum(score(r, "second_claims") for r in self.runs),
        }
        self.assertEqual({key for key, _ in controls}, set(expected))
        for key, body in controls:
            with self.subTest(mode=key):
                self.assertIn(f"{expected[key]}/{len(self.runs)}", body)
                self.assertNotIn("hidden", body)

    def test_grader_shows_the_recorded_call_labels_together(self):
        from build import report
        from costs import estimate, load_usage

        page = report(estimate(self.rows, load_usage()))
        section = page.split('id="grader"', 1)[1].split("</section>", 1)[0]
        visible = section.split("<details", 1)[0]
        labels = re.findall(r"<td>(\d+)</td><td>([A-Z]?\d+)</td>", visible)
        self.assertEqual(labels, [("7", "7"), ("20", "A13"), ("24", "8")])
        self.assertIn("data/hono-events.json", visible)
        self.assertNotIn("npm test", visible)
