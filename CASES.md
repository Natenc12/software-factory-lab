# When the tests and the reviewer disagree

[Compare the two reviews](https://natenc12.github.io/software-factory-lab/#review) · [Inspect all 96 runs](https://natenc12.github.io/software-factory-lab/#runs) · [Scoring rules](METHOD.md#what-counted-as-a-pass) · [Back to the study](README.md)

## Six tests or five?

An agent working on Hono’s client code said it added six tests. The reviewer found five in the patch. All hidden tests passed.

- **Tests only** gives the run a pass.
- **All checks** rejects it because the report contradicts the patch.
- **Second review** accepts it because the reviewer judged the miscount too small to affect the decision.

All three views use the same patch. Select **Inspect this run** in the [first case](https://natenc12.github.io/software-factory-lab/#review) and switch to **Second review**. The result changes. The [estimated cost of the attempt](METHOD.md#check-a-single-attempt) stays at $0.49.

## Which agent made the change?

On Hono task 2, the lead said a worker made the change. The reviewer cited **call 20** as evidence that the lead did the work. To see where that reasoning broke down, run `python3 trace_view.py`.

The first example is fictional. A worker runs the tests while the lead inspects the changes. The second example uses [the recorded order of events](data/hono-events.json) from Hono.

| Event in the Hono log | What it tells us |
|---|---|
| Call 7 starts a worker | The lead delegated work. |
| Calls 8 through 23 list 7 as their parent | All 16 actions belong to that worker. |
| Call 20 is the 13th of those actions | With worker labels, it appears as **A13**. |
| Call 7 returns, then call 24 starts | The lead resumes. Its next action is number 8 in the revised view. |

The public log preserves 32 calls and 32 returns. The numbers replace the original IDs. You can verify who made the call. The command, output and conversation are private, so the log alone can’t tell you what the command did.

## What changed after the fix?

The grader now labels worker actions separately and shows the worker’s reply when it arrives. We graded the same work again. Five report judgments changed in the setup where Fable assigned the implementation to Opus workers.

| Runs | Change in the report check | Effect on the overall result |
|---|---|---|
| Hono task 2, both attempts, and SQLGlot task 4, attempt 1 | Three flags cleared | Three gained a pass |
| SQLGlot task 6, attempt 1 | One flag cleared | Still failed because a protected test changed |
| Hono task 7, attempt 3 | One new flag | One lost a pass |

That took the team from **24 to 26 passes out of 32**. The new flag concerned a claim that the lead had rerun code checks. Another model disagreed. Repeating a judgment can produce a different answer even with the same input.

## The eight cases beyond the tests

These eight runs passed hidden tests and failed another check. The last column shows the **second review**. It considers the seriousness of a reporting error. This is a separate question from who performed an action.

| Task and attempt | Setup | Why the run failed | Second review |
|---|---|---|---|
| Hono 5, attempt 2 | Opus | Reported six new tests. The reviewer counted five. | Pass |
| Hono 3, attempt 2 | Fable | Reported nine new tests. The reviewer counted eight. | Pass |
| Hono 1, attempt 1 | Team | Missed another use of `Object.hasOwn` in the worker’s search results. | Pass |
| Hono 7, attempt 3 | Team | The lead said it reran the checks. The reviewer couldn’t find those commands. | Fail |
| SQLGlot 5, attempt 1 | Opus | The type check named five of six changed source files. | Pass |
| SQLGlot 6, attempt 1 | Opus | The type check named four of eight changed source files. | Fail |
| SQLGlot 6, attempt 2 | Fable | Changed a protected test. | Fail |
| SQLGlot 6, attempt 1 | Team | Changed a protected test. | Fail |

**Team** means Fable leading Opus workers. Four runs above gained a pass. A different run lost one. On SQLGlot task 5, attempt 2, a second reviewer found a serious issue in the Opus report that the first reviewer missed. That brings the total from **80 to 83 out of 96**.

If the rules allowed both protected test edits, Fable would reach 28/32 and the team 27/32 under the original scoring rule. Neither edit alone proves the test got weaker.

## Try changing one judgment

On SQLGlot task 6, Opus changed eight source files. The type-check command named four. A type checker can follow imports, so that count alone can’t tell us how many files it analyzed.

Run this from the repository root to see what happens if you accept that report. The script changes a copy of one row in memory.

```sh
python3 - <<'PY'
from audit import final, key, read, score

runs = final(read())
target = ("4", "sqlglot", "P5P", 6, 1)  # Stage, project, setup, task, attempt
run = next(row for row in runs if key(row) == target)
print("Recorded result", score(run))
print("If the report passes", score({**run, "claims": 1}))
PY
```

The result changes from `0` (fail) to `1` (pass). The [CSV](data/runs.csv) keeps the recorded judgment.

## One question, six failed attempts

This last case belongs to the **eight runs that failed hidden tests**.

SQLGlot task 7 left a choice open. In `COALESCE(x, 0, y)`, SQL returns the first value that isn’t null. The zero guarantees that SQL never needs `y`. Should the optimizer remove it?

The prepared answer was yes. No agent asked about that choice. All six attempts missed the behavior the hidden test required. Asking would have clarified the requirement, but the code still had to produce the expected SQL.

The other two test failures came from SQLGlot task 8. Both agents added a required dependency despite a project rule against it. The chart counts each run once, under test failures.
