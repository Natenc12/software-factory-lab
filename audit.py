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
    """Each tuple identifies one retained run. Attempt 3 replaces two discarded attempts."""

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
        if not (
            0 <= r["corrections"] <= r["stops"] and r["tokens"] > 0 and 0 < r["seconds"] < float("inf")
        ):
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
    """Use the ticket as the comparison unit. Attempt numbers have no cross-arm pairing."""
    groups = defaultdict(Counter)
    for r in runs:
        groups[(r["project"], r["ticket"])][r["arm"]] += score(r)
    return dict(sorted(groups.items()))


def report(rows):
    print(f"Checked {len(rows)} retained standard-ticket verdicts against their stored labels. All match.")
    print("\nWorkflow comparison on the app     Passed   Mean tokens   Stops")
    for arm, label in EARLY.items():
        group = [r for r in rows if r["stage"] in ("1", "1-confirm") and r["arm"] == arm]
        print(
            f"{label:32} {sum(map(score, group)):2}/{len(group)} {mean(r['tokens'] for r in group):13,.0f}"
            f" {sum(r['stops'] for r in group):7}"
        )
    runs = final(rows)
    print("\nHono + SQLGlot           Tests  Initial  Corrected  Second   Mean tokens  Minutes")
    for arm, name in ARMS.items():
        group = [r for r in runs if r["arm"] == arm]
        counts = [sum(r["tests"] for r in group)]
        counts.extend(
            sum(score(r, field) for r in group) for field in ("initial_claims", "claims", "second_claims")
        )
        print(
            f"{name:23} "
            + "  ".join(f"{n:3}/{len(group)}" for n in counts)
            + f" {mean(r['tokens'] for r in group):14,.0f} {mean(r['seconds'] for r in group) / 60:9.1f}"
        )
    print("\nFull rubric by ticket. Each column gives passes out of two.")
    print("Ticket            Opus   Fable   Delegated")
    counts = Counter()
    for (project, ticket), c in paired(runs).items():
        print(f"{project:8} T{ticket:<4} {c['P5P']:6} {c['P5PF']:7} {c['P6P']:9}")
        counts["tie" if c["P5P"] == c["P5PF"] else "Opus" if c["P5P"] > c["P5PF"] else "Fable"] += 1
    print(
        f"Direct setups: {counts['tie']} ties, Opus ahead on {counts['Opus']}, Fable ahead on {counts['Fable']}."
    )
    print("Correction rounds:", sum(r["corrections"] for r in runs))
    print("Hidden failures:", dict(Counter((r["project"], r["ticket"]) for r in runs if not r["tests"])))
    for field, name in (("initial_claims", "Worker attribution"), ("second_claims", "Severity check")):
        pairs = (
            [(score(r, field), score(r)) for r in runs]
            if field == "initial_claims"
            else [(score(r), score(r, field)) for r in runs]
        )
        print(f"{name}: {pairs.count((0, 1))} gained, {pairs.count((1, 0))} lost.")
    print("\nPassed hidden tests but failed another check")
    for r in runs:
        if r["tests"] and not score(r):
            print("  ", *key(r)[1:], " -> ", ", ".join(g for g in BUILD if not r[g]))
    print(f"\n{sum(r['tests'] for r in runs)} passed tests. {sum(map(score, runs))} cleared all checks.")


if __name__ == "__main__":
    report(read())
