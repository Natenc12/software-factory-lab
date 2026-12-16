"""Recompute the lab's decisions from per-run evidence, using only Python's standard library."""

import csv
from collections import Counter, defaultdict
from itertools import product
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parent
ARMS = {"P5P": "Opus", "P5PF": "Fable", "P6P": "Fable + Opus workers"}
EARLY = {
    "P0": "Ticket only",
    "P1": "Short guide",
    "P1R": "Guide + reviewer",
    "P3": "Contract first",
    "P2": "Long checklist",
}
BUILD = ("tests", "scope", "claims", "autonomy")
REVIEW = ("bugs", "alarms", "claims")
EXTRA = ("initial_claims", "second_claims", "second_verdict")


def design():
    """Yield one key per retained run. In two cases, attempt 3 replaces a discarded attempt 2."""

    def block(stage, projects, arms, tickets, repeats):
        for project, arm, ticket, attempt in product(projects, arms, tickets, repeats):
            if (project, arm, ticket, attempt) in {("app", "P5PA", 10, 2), ("hono", "P6P", 7, 2)}:
                attempt = 3
            yield stage, project, arm, ticket, attempt

    first = range(1, 9)
    harder = (2, 5, 6, 7, 9, 10, 11, 12)
    yield from block("1", ["app"], [*EARLY, "P4"], first, [1])
    yield from block("1-confirm", ["app"], EARLY, first, [2, 3])
    yield from block("2", ["app"], ["P1"], range(9, 13), [1, 2])
    yield from block("2", ["app"], ["P1T", "P1L", "P1A", "P5", "P5P"], harder, [1, 2])
    yield from block("2b", ["app"], ["P1A", "P5P"], harder, [3])
    yield from block("2b", ["app"], ["P5PA"], harder, [1, 2])
    yield from block("4", ["hono", "sqlglot"], ARMS, first, [1, 2])


def key(r):
    return tuple(r[field] for field in ("stage", "project", "arm", "ticket", "attempt"))


def gates(r):
    return REVIEW if r["project"] == "app" and r["ticket"] == 8 else BUILD


def score(r, claim_field="claims"):
    return int(all(r[claim_field if field == "claims" else field] for field in gates(r)))


def validate(rows):
    observed, expected = Counter(map(key, rows)), Counter(design())
    if observed != expected:
        raise ValueError(f"Missing {expected - observed}, unexpected {observed - expected}")
    for r in rows:
        required = {*gates(r), "verdict"}
        if r["stage"] == "4":
            required.update(EXTRA)
        for name in {*BUILD, *REVIEW, "verdict", *EXTRA}:
            if r[name] not in ((0, 1) if name in required else (None,)):
                raise ValueError(f"{key(r)} invalid {name}")
        if score(r) != r["verdict"]:
            raise ValueError(f"{key(r)} primary verdict mismatch")
        if r["stage"] == "4" and (not r["autonomy"] or score(r, "second_claims") != r["second_verdict"]):
            raise ValueError(f"{key(r)} second reading mismatch")
        if not (0 <= r["corrections"] <= r["stops"] and r["tokens"] > 0 and 0 < r["seconds"] < float("inf")):
            raise ValueError(f"{key(r)} invalid measurements")


def read(path=ROOT / "data/runs.csv"):
    with path.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        for name, value in r.items():
            if name not in ("project", "stage", "arm"):
                cast = float if name == "seconds" else int
                r[name] = cast(value) if value != "" else None
    validate(rows)
    return rows


def final(rows):
    return [r for r in rows if r["stage"] == "4"]


def paired(runs):
    """Count passes by task. Attempt numbers are local to each setup."""
    groups = defaultdict(Counter)
    for r in runs:
        groups[(r["project"], r["ticket"])][r["arm"]] += score(r)
    return dict(sorted(groups.items()))


PROJECTS = {"hono": "Hono", "sqlglot": "SQLGlot"}
CHECKS = {"scope": "Protected test edited", "claims": "Report flagged", "autonomy": "Correction needed"}


def show_workflows(rows):
    print("\nPrivate app · 24 attempts per workflow")
    print(f"{'Workflow':24} {'Passed':>7} {'Avg. tokens':>13} {'Stops for input':>16}")
    for arm, label in EARLY.items():
        group = [r for r in rows if r["stage"] in ("1", "1-confirm") and r["arm"] == arm]
        passed = f"{sum(map(score, group))}/{len(group)}"
        tokens = mean(r["tokens"] for r in group)
        stops = sum(r["stops"] for r in group)
        print(f"{label:24} {passed:>7} {tokens:13,.0f} {stops:16}")


def show_setups(runs):
    print("\nHono and SQLGlot · 32 attempts per setup")
    print(
        f"{'Setup':21} {'Tests':>5} {'Old log':>8} {'All checks':>11} {'Review':>7} {'Tokens':>10} {'Min':>6}"
    )
    for arm, label in ARMS.items():
        group = [r for r in runs if r["arm"] == arm]
        tests = sum(r["tests"] for r in group)
        original = sum(score(r, "initial_claims") for r in group)
        primary = sum(map(score, group))
        reviewed = sum(score(r, "second_claims") for r in group)
        tokens = mean(r["tokens"] for r in group)
        minutes = mean(r["seconds"] for r in group) / 60
        print(f"{label:21} {tests:5} {original:8} {primary:11} {reviewed:7} {tokens:10,.0f} {minutes:6.1f}")
    print("Old log = before worker labels. Review = second review of report errors.")
    print("Tokens and minutes are averages per run.")


def show_tasks(runs):
    print("\nAll checks · passes out of two attempts per task")
    print(f"{'Project':10} {'Task':>4} {'Opus':>6} {'Fable':>7} {'Fable + Opus workers':>22}")
    results = Counter()
    for (project, ticket), passed in paired(runs).items():
        opus, fable, team = passed["P5P"], passed["P5PF"], passed["P6P"]
        print(f"{PROJECTS[project]:10} {ticket:4} {opus:6} {fable:7} {team:22}")
        if opus == fable:
            results["tie"] += 1
        else:
            results["Opus" if opus > fable else "Fable"] += 1
    print(
        f"Opus and Fable tied on {results['tie']} tasks. "
        f"Opus led on {results['Opus']} and Fable on {results['Fable']}."
    )
    print(f"Correction rounds across all setups: {sum(r['corrections'] for r in runs)}")


def show_disputes(runs):
    print("\nRuns that passed hidden tests but failed another check")
    print(f"{'Project':10} {'Task':>4} {'Attempt':>8}   {'Setup':22} Reason")
    for run in sorted(runs, key=key):
        if run["tests"] and not score(run):
            reason = ", ".join(text for field, text in CHECKS.items() if not run[field])
            project, setup = PROJECTS[run["project"]], ARMS[run["arm"]]
            print(f"{project:10} {run['ticket']:4} {run['attempt']:8}   {setup:22} {reason}")

    failures = Counter((r["project"], r["ticket"]) for r in runs if not r["tests"])
    print("\nRuns that failed hidden tests")
    for (project, task), count in sorted(failures.items()):
        print(f"  {PROJECTS[project]} task {task} · {count} failed attempts")

    print("\nChanges in verdicts")
    for label, before, after in [
        ("Adding worker labels", "initial_claims", "claims"),
        ("Second review", "claims", "second_claims"),
    ]:
        changes = Counter((score(r, before), score(r, after)) for r in runs)
        print(f"  {label} · {changes[0, 1]} gained a pass and {changes[1, 0]} lost one.")


def report(rows):
    runs = final(rows)
    print(f"All {len(rows)} recorded verdicts match their stored checks.")
    print(
        f"Final {len(runs)} runs · {sum(r['tests'] for r in runs)} passed hidden tests, "
        f"{sum(map(score, runs))} passed all checks, "
        f"{sum(r['second_verdict'] for r in runs)} passed the second review."
    )
    show_workflows(rows)
    show_setups(runs)
    show_tasks(runs)
    show_disputes(runs)


if __name__ == "__main__":
    report(read())
