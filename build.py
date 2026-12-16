"""Build the offline report and GitHub figure from the same validated data."""

import argparse
import html
import json
from statistics import mean

from audit import ARMS, ROOT, final, read, score
from trace_view import tool_calls


def display(r, mode):
    if not r["tests"]:
        return "tests"
    if mode == "tests":
        return "pass"
    if not r["scope"]:
        return "scope"
    if not r["autonomy"]:
        raise ValueError("The historical final round has no rescues")
    return "pass" if r["second_claims" if mode == "second" else "claims"] else "claims"


def prepare(runs, evidence):
    """Pair each run with its outcome in each of the three views."""
    cases = set()
    changed = set()
    data = []
    for r in runs:
        ident = f"{r['project']}-{r['arm']}-{r['ticket']}-{r['attempt']}"
        modes = {mode: display(r, mode) for mode in ["tests", "full", "second"]}
        expected = {"tests": r["tests"], "full": score(r), "second": score(r, "second_claims")}
        if any((modes[m] == "pass") != expected[m] for m in modes):
            raise ValueError(f"Display disagrees with audit for {ident}")
        if r["tests"] and not r["verdict"]:
            cases.add(ident)
        if r["second_verdict"] != r["verdict"]:
            changed.add(ident)
        data.append({**r, "id": ident, "display": modes})
    ids = {r["id"] for r in data}
    if len(ids) != 96 or len(cases) != 8 or len(changed) != 5:
        raise ValueError("Unexpected run count or tour length")
    guided = cases | changed
    if not guided <= evidence.keys() <= ids:
        raise ValueError("Case descriptions do not match the guided runs")
    if any(not isinstance(note, str) or not note.strip() for note in evidence.values()):
        raise ValueError("Case descriptions cannot be blank")
    return data


def inline(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":")).replace("<", r"\u003c")


def report(runs):
    folder = ROOT / "web"
    template = (folder / "report.html").read_text(encoding="utf-8")
    evidence = json.loads((folder / "cases.json").read_text(encoding="utf-8"))
    data = prepare(runs, evidence)
    table = []
    for arm, label in ARMS.items():
        group = [r for r in runs if r["arm"] == arm]
        table.append(
            f'<tr><th scope="row">{label}</th><td>{sum(map(score, group))}/32</td>'
            f"<td>{mean(r['tokens'] for r in group):,.0f}</td>"
            f"<td>{mean(r['seconds'] for r in group) / 60:.1f}</td></tr>"
        )
    flat = tool_calls(ROOT / "examples", flat=True)
    trace = tool_calls(ROOT / "examples").split("\n\n")[-1]
    return (
        template.replace("__TABLE__", "".join(table))
        .replace("__TRACE__", html.escape(trace).replace("-&gt;", "→"))
        .replace("__FLAT__", html.escape(flat).replace("-&gt;", "→"))
        .replace("__CSS__", (folder / "style.css").read_text(encoding="utf-8"))
        .replace("__JS__", (folder / "report.js").read_text(encoding="utf-8"))
        .replace("__EVIDENCE__", inline(evidence))
        .replace("__DATA__", inline(data))
    )


def figure(runs):
    colors = {"pass": "#98d9b6", "tests": "#ff906e", "claims": "#cfbcff", "scope": "#ffda79"}
    symbols = {"pass": "", "tests": "×", "claims": "!", "scope": "−"}
    marks = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1080 475" width="1080" height="475">',
        "<title>96 runs on Hono and SQLGlot, grouped by setup and task</title>",
        '<rect width="1080" height="475" rx="18" fill="#162a26"/>',
    ]

    def text(x, y, s, size=18, color="#fff", anchor="start", weight=400):
        marks.append(
            f'<text x="{x}" y="{y}" text-anchor="{anchor}" fill="{color}" '
            f'font-family="Arial, sans-serif" font-size="{size}" font-weight="{weight}">{s}</text>'
        )

    def tile(x, y, kind):
        marks.append(f'<rect x="{x}" y="{y}" width="32" height="32" rx="5" fill="{colors[kind]}"/>')
        if symbols[kind]:
            text(x + 16, y + 23, symbols[kind], 22, "#162a26", "middle", 700)

    text(38, 54, "How the 96 runs scored", 32, weight=700)
    text(1040, 52, "16 tasks   ×   3 setups   ×   2 attempts", 20, "#c8ded3", "end")
    for x, title in [(240, "Hono"), (590, "SQLGlot")]:
        text(x + 156, 103, title, 22, anchor="middle", weight=700)
        for t in range(8):
            text(x + 16 + 40 * t, 133, t + 1, 17, "#c8ded3", "middle")
    text(1040, 133, "Passed", 17, "#c8ded3", "end")
    counts = dict.fromkeys(colors, 0)
    for i, arm in enumerate(ARMS):
        y = 146 + 87 * i
        group = [r for r in runs if r["arm"] == arm]
        text(38, y + 31, ["Opus", "Fable", "Fable lead"][i], 24, weight=700)
        text(38, y + 55, ["5.5", "5.2", "Opus workers"][i], 17, "#c8ded3")
        text(1040, y + 43, f"{sum(map(score, group))} / 32", 23, anchor="end")
        for r in group:
            x = 240 if r["project"] == "hono" else 590
            kind = display(r, "full")
            counts[kind] += 1
            tile(x + (r["ticket"] - 1) * 40, y + 38 * (r["attempt"] != 1), kind)
    for (kind, total), x, desc in zip(
        counts.items(),
        [38, 247, 485, 765],
        ["passed all", "failed tests", "reports flagged", "protected test edits"],
    ):
        tile(x, 418, kind)
        text(x + 43, 441, f"{total} {desc}", 20)
    return "\n".join([*marks, "</svg>\n"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    runs = final(read())
    for filename, content in [("index.html", report(runs)), ("runs.svg", figure(runs))]:
        path = ROOT / "docs" / filename
        if args.check:
            if not path.exists() or path.read_text(encoding="utf-8") != content:
                raise SystemExit(f"Out of date: {filename}. Run python3 build.py.")
        else:
            path.write_text(content, encoding="utf-8")
