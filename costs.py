"""Reconstruct November 2026 list-price estimates from recorded token counts."""

import argparse
import csv
import sys
from collections import defaultdict
from decimal import Decimal
from statistics import mean

from audit import EARLY, PROJECTS, ROOT, final, key, read, score

KEYS = ("stage", "project", "arm", "ticket", "attempt")
COUNTERS = ("input", "output", "cache_write", "cache_read")
MODELS = {"opus": "Opus 5.5", "fable": "Fable 5.2"}
SETUPS = {"P5P": MODELS["opus"], "P5PF": MODELS["fable"], "P6P": "Fable + Opus workers"}
# USD per million tokens in the original experiment, in COUNTERS order.
RATES = {
    "opus": dict(zip(COUNTERS, map(Decimal, ("4", "20", "8", "0.20")), strict=True)),
    "fable": dict(zip(COUNTERS, map(Decimal, ("8", "40", "16", "0.20")), strict=True)),
}


def price(model, counts):
    return sum(counts[field] * rate for field, rate in RATES[model].items()) / 1_000_000


def load_usage(path=ROOT / "data/usage.csv"):
    with path.open(encoding="utf-8", newline="") as source:
        reader = csv.DictReader(source)
        if reader.fieldnames != [*KEYS, "model", *COUNTERS]:
            raise ValueError("Unexpected usage columns")
        rows = list(reader)
    for row in rows:
        for field in ("ticket", "attempt", *COUNTERS):
            if row.get(field) is None or not row[field].isdecimal() or None in row:
                raise ValueError(f"Invalid usage row for {key(row)}")
            row[field] = int(row[field])
    return rows


def estimate(rows, usage):
    """Match each retained attempt to exactly one set of counters per recorded model."""
    groups = defaultdict(dict)
    for entry in usage:
        group = groups[key(entry)]
        model = entry["model"]
        if model in group or model not in RATES:
            raise ValueError(f"Invalid or duplicate model for {key(entry)}")
        counts = {field: entry[field] for field in COUNTERS}
        if any(type(value) is not int or value < 0 for value in counts.values()):
            raise ValueError(f"Invalid token count for {key(entry)}")
        group[model] = counts

    priced = []
    for row in rows:
        group = groups.pop(key(row), {})
        expected = {"P5PF": {"fable"}, "P6P": {"fable", "opus"}}.get(row["arm"], {"opus"})
        if group.keys() != expected:
            raise ValueError(f"Missing or unexpected model for {key(row)}")
        counted = sum(c[field] for c in group.values() for field in ("input", "output", "cache_write"))
        if counted != row["tokens"]:
            raise ValueError(f"Token total differs from runs.csv for {key(row)}")
        by_model = {model: price(model, counts) for model, counts in group.items()}
        priced.append({**row, "usage": group, "by_model": by_model, "usd": sum(by_model.values())})
    if groups:
        raise ValueError(f"Unexpected usage for {next(iter(groups))}")
    return priced


def summarize(rows, labels):
    groups = []
    for arm, name in labels.items():
        group = [r for r in rows if r["arm"] == arm]
        total = sum(r["usd"] for r in group)
        passed = sum(map(score, group))
        groups.append(
            {
                "arm": arm,
                "name": name,
                "passed": passed,
                "runs": len(group),
                "total": total,
                "run": total / len(group),
                "pass": total / passed,
                "minutes": mean(r["seconds"] for r in group) / 60,
                "tokens": round(mean(r["tokens"] for r in group)),
                "stops": sum(r["stops"] for r in group),
            }
        )
    return sorted(groups, key=lambda item: item["run"])


def compare(rows):
    """Only compare setups that tried the same tasks the same number of times."""
    early = [r for r in rows if r["stage"] in ("1", "1-confirm") and r["arm"] in EARLY]
    return {"models": summarize(final(rows), SETUPS), "workflows": summarize(early, EARLY)}


def task_averages(rows):
    """Average retained attempts within a task before comparing setups."""
    pairs = defaultdict(list)
    for run in final(rows):
        pairs[run["project"], run["ticket"], run["arm"]].append(run)
    tasks = defaultdict(dict)
    for (project, ticket, arm), pair in sorted(pairs.items()):
        if len(pair) != 2:
            raise ValueError(f"Expected two attempts for {project} task {ticket} with {arm}")
        tasks[project, ticket][arm] = {
            "cost": mean(r["usd"] for r in pair),
            "minutes": mean(r["seconds"] for r in pair) / 60,
        }
    return dict(tasks)


def show_tasks(rows):
    print("Per attempt, including failures. Each entry averages two runs.")
    print(f"{'Task':13}" + "".join(f"{name:>22}" for name in SETUPS.values()))
    for (project, ticket), setups in task_averages(rows).items():
        print(f"{PROJECTS[project]:9} {ticket:>3}", end="")
        for arm in SETUPS:
            item = setups[arm]
            print(f"   ${item['cost']:>5.2f}  {item['minutes']:>6.1f} min", end="")
        print()


def export(rows, out):
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow([*KEYS, "verdict", "opus_usd", "fable_usd", "list_price_usd"])
    for row in rows:
        costs = [f"{row['by_model'][m]:.7f}" if m in row["by_model"] else "" for m in MODELS]
        writer.writerow([*key(row), score(row), *costs, f"{row['usd']:.7f}"])


def show(rows):
    print("Estimated USD at November 2026 list prices. Totals include failed attempts.")
    for name, groups in compare(rows).items():
        print("\n" + ("Hono and SQLGlot" if name == "models" else "Private app"))
        print(f"{'Setup':24} {'Passed':>7} {'Total':>8} {'Per run':>8} {'Per pass':>9} {'Min/run':>8}")
        for group in groups:
            passed = f"{group['passed']}/{group['runs']}"
            print(
                f"{group['name']:24} {passed:>7} {group['total']:8.2f}"
                f" {group['run']:8.2f} {group['pass']:9.2f} {group['minutes']:8.1f}"
            )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    view = parser.add_mutually_exclusive_group()
    view.add_argument("--csv", action="store_true", help="Print per-run estimates for all 344 runs")
    view.add_argument("--tasks", action="store_true", help="Compare costs and time on the same 16 tasks")
    args = parser.parse_args()
    rows = estimate(read(), load_usage())
    if args.csv:
        export(rows, sys.stdout)
    elif args.tasks:
        show_tasks(rows)
    else:
        show(rows)
