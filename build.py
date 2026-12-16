"""Build the offline report and GitHub figure from the same validated data."""

import argparse
import base64
import html
import io
import json
import re

from audit import ARMS, ROOT, final, read, score
from costs import (
    COUNTERS,
    MODELS,
    RATES,
    SETUPS,
    compare,
    estimate,
    export,
    load_usage,
    summarize,
    task_averages,
)
from trace_view import projected_calls, tool_calls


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


WEB = ROOT / "web"


def inline(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":")).replace("<", r"\u003c")


def fonts():
    """Keep the report usable offline, including the licenses for both bundled fonts."""
    parts = []
    for name, family, weight in [("geist", "Geist", "100 900"), ("ibm-plex-mono", "Plex", "500")]:
        source = WEB / "fonts" / name
        license_text = source.with_suffix(".txt").read_text(encoding="utf-8")
        data = base64.b64encode(source.with_suffix(".woff2").read_bytes()).decode()
        parts.append(
            f"/* {name}.woff2\n{license_text}*/\n"
            f"@font-face {{font-family:{family};font-weight:{weight};font-display:swap;"
            f"src:url(data:font/woff2;base64,{data}) format('woff2')}}"
        )
    return "\n".join(parts)


def price_rows(groups):
    """Render the initial chart in HTML so the results are readable without scripts."""
    rows = []
    for name, group in groups.items():
        hidden = " hidden" if name == "workflows" else ""
        rows.append(f'<tbody id="prices-{name}"{hidden}>')
        limit = max(r["pass"] for r in group)
        for item in sorted(group, key=lambda r: r["pass"]):
            minutes = f"{item['minutes']:.1f} min"
            extra = f"{item['tokens']:,}" if name == "models" else str(item["stops"])
            unit = "tokens" if name == "models" else "stops"
            width = item["pass"] / limit * 100
            rows.append(
                f'<tr data-arm="{item["arm"]}" data-run="{item["run"]}" data-pass="{item["pass"]}" '
                f'data-total="{item["total"]}" '
                f'data-attempts="{item["runs"]}" data-passed="{item["passed"]}">'
                f'<th scope="row"><span>{item["name"]}</span>'
                f'<small class="compact">{minutes} · {extra} {unit}</small></th>'
                f'<td><div class="price"><span aria-hidden="true" class="track"><i style="width:{width:.3f}%">'
                f"</i></span><b>${item['pass']:.2f}</b></div></td>"
                f'<td>{item["passed"]}<span class="of"> / {item["runs"]}</span></td>'
                f'<td class="wide">{minutes}</td><td class="wide">{extra}</td></tr>'
            )
        rows.append("</tbody>")
    return "\n".join(rows)


def rates_table():
    rows = []
    for model, name in MODELS.items():
        cells = "".join(f"<td>${RATES[model][field]}</td>" for field in COUNTERS)
        rows.append(f'<tr><th scope="row">{name}</th>{cells}</tr>')
    return "".join(rows)


def case_examples(data, reviews):
    flagged = {r["id"]: r for r in data if r["tests"] and not r["verdict"]}
    if reviews.keys() != flagged.keys():
        raise ValueError("Review examples must cover exactly the eight flagged runs")
    articles = []
    for ident, note in reviews.items():
        run = flagged[ident]
        hidden = ' hidden="hidden"' if articles else ""
        lines = [
            f'<article data-case="{ident}"{hidden}>',
            f"<h3>{html.escape(note['title'])}</h3>",
        ]
        for field, label, reason in (
            ("verdict", "Original review", "original"),
            ("second_verdict", "Second review", "second"),
        ):
            if not note.get(reason, "").strip():
                raise ValueError(f"Missing {label} explanation for {ident}")
            status, verdict = ("ok", "Pass") if run[field] else ("bad", "Fail")
            lines.append(
                f'<div data-score="{field}"><span>{label}</span><strong class="{status}">{verdict}</strong>'
                f"<p>{html.escape(note[reason])}</p></div>"
            )
        lines.append("</article>")
        articles.append("\n".join(lines))
    return "\n".join(articles)


def recorded_labels():
    """Pair the two renderings of the same Hono calls in their recorded order."""
    before, after = projected_calls()
    labels = r"^ *([A-Z]?\d+)\. "
    mapping = dict(
        zip(re.findall(labels, before, re.MULTILINE), re.findall(labels, after, re.MULTILINE), strict=True)
    )
    actions = {"7": "Lead starts a worker", "20": "Worker runs the command", "24": "Lead resumes work"}
    return "".join(
        f'<tr><th scope="row">{description}</th><td>{number}</td><td>{mapping[number]}</td></tr>'
        for number, description in actions.items()
    )


def report(rows):
    def source(name):
        return (WEB / name).read_text(encoding="utf-8")

    evidence = json.loads(source("cases.json"))
    reviews = json.loads(source("reviews.json"))
    data = prepare(final(rows), evidence)
    groups = compare(rows)
    # Keep Decimal precision in the calculations and CSV. Only the chart needs JS numbers.
    for run in data:
        run["usd"] = float(run["usd"])
        run["by_model"] = {model: float(usd) for model, usd in run["by_model"].items()}
    averages = []
    for (project, ticket), setups in task_averages(rows).items():
        for metrics in setups.values():
            metrics["cost"] = float(metrics["cost"])
        averages.append({"project": project, "ticket": ticket, "setups": setups})
    opus, fable, _team = groups["models"]
    guide = groups["workflows"][0]
    if (
        opus["arm"] != "P5P"
        or fable["arm"] != "P5PF"
        or opus["passed"] != fable["passed"]
        or guide["arm"] != "P1"
    ):
        raise ValueError("Revisit the headline for these results")
    saving = 1 - opus["run"] / fable["run"]
    speed = opus["minutes"] - fable["minutes"]
    lead = (
        f"Opus and Fable each passed <strong>{opus['passed']} of {opus['runs']} runs</strong>. "
        f"Opus cost an estimated <strong>{saving:.0%} less</strong>. "
        f"Fable finished {speed:.1f} minutes faster on average."
    )
    checklist = next(g for g in groups["workflows"] if g["arm"] == "P2")
    workflow_lead = (
        f"On a private app, the one-page guide cost the least and passed the most runs "
        f"(<strong>{guide['passed']} of {guide['runs']}</strong>). Opus asked for input "
        f"{guide['stops']} times with the guide and {checklist['stops']} times with the long checklist."
    )
    scores = {
        mode: sum(row["display"][mode] == "pass" for row in data) for mode in ("tests", "full", "second")
    }
    flat = tool_calls(ROOT / "examples", flat=True)
    trace = tool_calls(ROOT / "examples").split("\n\n")[-1]
    return (
        source("report.html")
        .replace("__PRESS__", source("press.svg").replace("__PRICE__", f"${opus['pass']:.2f}"))
        .replace("__LEAD__", lead)
        .replace("__WORKFLOW_LEAD__", workflow_lead)
        .replace("__TEST_COUNT__", f"{scores['tests']}/{len(data)}")
        .replace("__FULL_COUNT__", f"{scores['full']}/{len(data)}")
        .replace("__SECOND_COUNT__", f"{scores['second']}/{len(data)}")
        .replace("__RECORDED_LABELS__", recorded_labels())
        .replace("__TABLE__", price_rows(groups))
        .replace("__RATES__", rates_table())
        .replace("__TRACE__", html.escape(trace).replace("-&gt;", "→"))
        .replace("__FLAT__", html.escape(flat).replace("-&gt;", "→"))
        .replace("__FONTS__", fonts())
        .replace("__CSS__", source("style.css"))
        .replace("__JS__", source("report.js"))
        .replace("__EVIDENCE__", inline(evidence))
        .replace("__EXAMPLES__", case_examples(data, reviews))
        .replace("__PAIRS__", inline({key: item["pair"] for key, item in reviews.items()}))
        .replace("__MODELS__", inline(MODELS))
        .replace("__AVERAGES__", inline(averages))
        .replace("__DATA__", inline(data))
    )


def figure(runs):
    """Render the same 96 verdicts as a static, light-background chart for GitHub."""
    colors = {"pass": "#b1d1c1", "tests": "#ff7745", "claims": "#f3cc68", "scope": "#cebfe7"}
    symbols = {"pass": "", "tests": "×", "claims": "!", "scope": "−"}
    marks = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1080 480" width="1080" height="480">',
        "<title>All checks and estimated cost per pass on 16 Hono and SQLGlot tasks</title>",
        '<rect width="1080" height="480" fill="#faf9f6"/>',
    ]

    def text(x, y, s, size=18, color="#24251f", anchor="start", weight=400):
        marks.append(
            f'<text x="{x}" y="{y}" text-anchor="{anchor}" fill="{color}" '
            f'font-family="Arial, sans-serif" font-size="{size}" font-weight="{weight}">{s}</text>'
        )

    def tile(x, y, kind):
        marks.append(f'<rect x="{x}" y="{y}" width="30" height="30" rx="4" fill="{colors[kind]}"/>')
        if symbols[kind]:
            text(x + 15, y + 22, symbols[kind], 22, anchor="middle", weight=700)

    text(35, 51, "Which attempts passed?", 31, weight=700)
    text(1045, 49, "Each column is one task. Each square is one run.", 20, "#575951", "end")
    for x, title in [(226, "Hono"), (532, "SQLGlot")]:
        text(x + 141, 97, title, 22, anchor="middle", weight=700)
        for t in range(8):
            text(x + 15 + 36 * t, 128, t + 1, 17, "#575951", "middle")
    text(919, 128, "Passed", 17, "#575951", "end")
    text(1045, 128, "Est. $ / pass", 17, "#575951", "end")
    counts = dict.fromkeys(colors, 0)
    costs = {r["arm"]: r["pass"] for r in summarize(runs, SETUPS)}
    for i, arm in enumerate(ARMS):
        y = 146 + 84 * i
        group = [r for r in runs if r["arm"] == arm]
        text(35, y + 29, ["Opus", "Fable", "Fable lead"][i], 23, weight=700)
        text(35, y + 52, ["5.5", "5.2", "Opus workers"][i], 18, "#575951")
        text(919, y + 41, f"{sum(map(score, group))}/32", 23, anchor="end")
        text(1045, y + 41, f"${costs[arm]:.2f}", 23, anchor="end", weight=700)
        for r in group:
            x = 226 if r["project"] == "hono" else 532
            kind = display(r, "full")
            counts[kind] += 1
            tile(x + (r["ticket"] - 1) * 36, y + 36 * (r["attempt"] != 1), kind)
    marks.append('<path d="M35 401H1045" stroke="#d2d3cc"/>')
    for (kind, total), x, desc in zip(
        counts.items(),
        [35, 242, 472, 748],
        ["passed all", "failed tests", "reports flagged", "protected test edits"],
        strict=True,
    ):
        tile(x, 424, kind)
        text(x + 42, 446, f"{total} {desc}", 20)
    return "\n".join([*marks, "</svg>\n"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    rows = estimate(read(), load_usage())
    csv_output = io.StringIO()
    export(rows, csv_output)
    pages = {"index.html": report(rows), "runs.svg": figure(final(rows)), "costs.csv": csv_output.getvalue()}
    for filename, content in pages.items():
        path = ROOT / "docs" / filename
        if args.check:
            if not path.exists() or path.read_text(encoding="utf-8") != content:
                raise SystemExit(f"Out of date: {filename}. Run python3 build.py.")
        else:
            path.write_text(content, encoding="utf-8")
