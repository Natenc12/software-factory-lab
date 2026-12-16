import csv
import io
import unittest
from decimal import Decimal

from audit import read
from costs import compare, estimate, export, load_usage, price, task_averages


class Costs(unittest.TestCase):
    def setUp(self):
        self.rows = read()
        self.usage = load_usage()

    def test_model_rates_and_cache_reads(self):
        counts = {"input": 48, "output": 8951, "cache_write": 24366, "cache_read": 579686}
        self.assertEqual(price("opus", counts), Decimal("0.4900772"))
        self.assertEqual(price("fable", counts), Decimal("0.8642172"))

    def test_model_breakdown_and_failed_runs(self):
        runs = estimate(self.rows, self.usage)
        self.assertEqual(len(runs), 344)
        models = compare(runs)["models"]
        self.assertEqual([r["passed"] for r in models], [27, 27, 26])
        for item, total, per_run, per_pass in zip(
            models,
            ["30.4858582", "43.8012212", "62.1643448"],
            ["0.95", "1.37", "1.94"],
            ["1.13", "1.62", "2.39"],
            strict=True,
        ):
            self.assertEqual(item["total"], Decimal(total))
            self.assertEqual(f"{item['run']:.2f}", per_run)
            self.assertEqual(f"{item['pass']:.2f}", per_pass)

    def test_workflows_share_the_same_attempts(self):
        groups = compare(estimate(self.rows, self.usage))["workflows"]
        self.assertEqual([r["arm"] for r in groups], ["P1", "P0", "P1R", "P2", "P3"])
        self.assertEqual([r["runs"] for r in groups], [24] * 5)
        self.assertEqual([r["passed"] for r in groups], [21, 17, 19, 16, 20])
        self.assertEqual([f"{r['run']:.2f}" for r in groups], ["1.14", "1.27", "1.70", "2.33", "2.64"])

    def test_rejects_missing_extra_and_duplicate_counts(self):
        lone = self.usage[0]
        for records in (self.usage[1:], [*self.usage, lone], [*self.usage, {**lone, "attempt": 99}]):
            with self.assertRaises(ValueError):
                estimate(self.rows, records)

    def test_requires_the_right_models_even_if_combined_tokens_match(self):
        worker = next(r for r in self.usage if r["arm"] == "P6P" and r["model"] == "opus")
        worker["model"] = "fable"
        with self.assertRaises(ValueError):
            estimate(self.rows, self.usage)

    def test_rejects_mismatched_totals_or_negative_counts(self):
        for field, change in (("input", 1), ("cache_read", -1)):
            row = self.usage[0]
            value = row[field] + change if change > 0 else change
            with self.assertRaises(ValueError):
                estimate(self.rows, [{**row, field: value}, *self.usage[1:]])

    def test_task_averages_include_both_retained_attempts(self):
        tasks = task_averages(estimate(self.rows, self.usage))
        self.assertEqual(len(tasks), 16)
        cheapest = [min(r, key=lambda arm: r[arm]["cost"]) for r in tasks.values()]
        fastest = [min(r, key=lambda arm: r[arm]["minutes"]) for r in tasks.values()]
        self.assertEqual(cheapest.count("P5P"), 15)
        self.assertEqual(fastest.count("P5PF"), 16)
        package = tasks["sqlglot", 8]
        self.assertEqual(package["P5PF"]["cost"], Decimal("1.5441179"))
        self.assertEqual(package["P5P"]["cost"], Decimal("1.7867728"))

    def test_export_keeps_exact_costs_keyed_by_attempt(self):
        runs = estimate(self.rows, self.usage)
        out = io.StringIO()
        export(runs, out)
        records = list(csv.DictReader(io.StringIO(out.getvalue())))
        self.assertEqual(len(records), 344)
        for run, row in zip(runs, records, strict=True):
            self.assertEqual(int(row["attempt"]), run["attempt"])
            self.assertEqual(Decimal(row["list_price_usd"]), run["usd"])
            self.assertEqual(Decimal(row["opus_usd"] or 0) + Decimal(row["fable_usd"] or 0), run["usd"])
