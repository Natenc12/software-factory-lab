# Software Factory Lab · Who ran the tests?

**[Explore 96 runs in the interactive report ↗](https://natenc12.github.io/software-factory-lab/)** · [Study design](METHOD.md) · [Disputed cases](CASES.md)

A coding agent said a worker made the change. The model grading the report said the lead did it. **The grader had lost track of who did what.**

On one Hono ticket, the judge cited tool call 20 as evidence against the lead. The original log put the lead and its worker in one numbered list. Look up [call 20](data/hono-events.json) and its parent is **7**, the call that launched the worker. With separate labels, the same action is **A13**, the worker’s thirteenth call.

| Flat list | With worker labels |
|---|---|
| 7. Agent → result already displayed | 7. Agent starts worker A |
| 20. Bash | A13. Bash |
| No separate return line | 7 returns after A16 |
| 24. Bash | 8. Bash by the lead |

I wanted to know how much process a coding agent needs before I can trust its pull request. This study shares a piece of the grader, its regression tests and an offline audit of the recorded scores.

## Try the two views

Run from the repository root with Python 3.11 or newer. No dependencies, network, credentials or model calls needed.

```sh
python3 trace_view.py
python3 audit.py
python3 -m unittest -v
```

- [Trace comparison](trace_view.py) shows a synthetic example, then the actual call order from Hono ticket 2 with the contents removed.
- [Score audit](audit.py) checks that the 344 recorded verdicts follow from the stored check labels. The labels include model judgments.
- [Interactive report](https://natenc12.github.io/software-factory-lab/) lets you explore the final 96 runs. Try **Second reading** and step through the five results that change. For offline use, open [docs/index.html](docs/index.html) from a clone.

## What changed when the grader changed?

After labeling worker calls and judging the same work again, **three delegated runs gained a pass and one lost it**. The delegated setup went from **24/32 to 26/32**. A separate model disagreed with the new loss on Hono ticket 7. The formatter problem is reproducible. The exact effect on the score is uncertain because model judgments vary.

## What did passing tests miss?

In the final comparison, **88 of 96 runs passed hidden tests. Of those 88, six reports drew a model flag and two runs touched protected tests.** That left 80 passes. Four of the six flagged reports passed a second reading focused on material errors. One previously accepted report failed, bringing the second reading to 83.

![96 runs across Hono and SQLGlot. Eight failed tests, six more had flagged reports, two more touched protected tests and 80 cleared all checks.](docs/runs.svg)

Each square is an attempt. Each project contributed five historical fixes, one feature, one ambiguous ticket and one conflicting request. A test failure takes priority in the chart when two checks fail. **Six of the eight hidden-test failures came from a single ambiguous SQLGlot ticket.** [Inspect the disputed cases](CASES.md).

## How the workflow was chosen

On the first application, five workflows each ran three times on eight tickets. A one-page guide passed **21/24** with **3 stops** for input. A long checklist passed **16/24** with **49 stops**. On harder tickets the study kept the guide and pointed to two skills, [check the request](workflow/check-the-ask.md) and [verify each claim](workflow/prove-each-claim.md).

The final comparison used that approach on Hono and SQLGlot.

| Setup | Hidden tests | Full rubric | Mean counted tokens | Mean minutes |
|---|---:|---:|---:|---:|
| Opus 5.5 | 30/32 | 27/32 | 63,467 | 14.6 |
| Fable 5.2 | 29/32 | 27/32 | 55,709 | 10.8 |
| Fable lead with Opus workers | 29/32 | 26/32 | 106,210 | 17.7 |

The direct setups tied on 12 of 16 tickets. Each led on two. Fable finished faster on average. The [pre-set rule](METHOD.md#the-final-comparison) required four more passes or at least 30% fewer correction rounds to switch. All three setups had zero correction rounds. Opus stayed the default by that rule. These short runs establish no general model ranking.

## Scope and authorship

I directed the study, reviewed the stage results and chose what to try next. Coding agents helped implement and operate the harness and grader. The lab retained **372 runs** across three codebases. The [CSV](data/runs.csv) covers the 344 standard-ticket runs. The other 28 varied the ticket description. The private project, live harness, answer keys and raw logs remain private. You can verify how scores were combined and how calls were labeled here. Repeating the original agent and judge sessions would require additional data and services.

The [tested workflow](workflow/GUIDE.md) informed [nstack](https://github.com/Natenc12/nstack/tree/main/work). The current plugin has a revised guide and request check. It no longer ships the separate claim-verification skill. The study did not evaluate today’s plugin or the board.

[Study design and data dictionary](METHOD.md) · [Case notes](CASES.md) · [Trace tests](test_trace.py) · [Score tests](test_audit.py)
