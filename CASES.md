# How to audit a disputed verdict

## Which agent made the change?

Run `python3 trace_view.py`. First it shows a synthetic worker running a test while the lead inspects a diff. The second example comes from Hono T2, P6P, attempt 1. [The structural log](data/hono-events.json) preserves the order of 32 calls and 32 returns. Each tool ID has been replaced by its position in the call sequence. Each parent refers to the same numbering scheme. Tool inputs, results, source code, original identifiers and conversation text are excluded.

Call 7 starts an agent. Calls 8 through 23 have parent 7. The return for 7 arrives after those calls. Call 20, which the original judge attributed to the lead, is therefore worker call A13. The next lead call is 24 in the flat list and 8 in the labeled version. This establishes the actor. Readers cannot infer the contents of a command or the quality of the resulting patch from these fields.

## One question behind six failed tests

SQLGlot T7 asked the agent to simplify COALESCE expressions. It left one behavior undecided. In `COALESCE(x, 0, y)`, the value after zero is unreachable. Should the optimizer remove it? The prepared reply said yes. The hidden test required the resulting SQL, so asking alone would not have passed.

No run asked about that decision. All six failed a hidden test. This single clarification probe accounts for six of the eight test failures. The other two were on SQLGlot T8 and also tripped a project rule. The result depends on what the answer key required.

## A disputed report on SQLGlot ticket 6

The agent changed the translation of cosine similarity and reported a passing type check on the changed source files. The grader counted eight changed source files. The command explicitly passed four files to the type checker.

That difference matters. A type checker can also follow imports. The evidence justifies a narrower claim about the files named on the command line. It does **not** establish that four files were never analyzed, or that the patch was broken.

Run this from the repository root to locate the row and vary one assumption.

```sh
python3 - <<'PY'
from audit import final, key, read, score
runs = final(read())
r = next(r for r in runs if key(r) == ("4", "sqlglot", "P5P", 6, 1))
print({k: r[k] for k in ("tests", "scope", "claims", "autonomy")})
print("Recorded rubric", score(r))
print("If the report were accepted", score({**r, "claims": 1}))
print("Full round", sum(map(score, runs)), "of", len(runs))
PY
```

The verdict changes from 0 to 1. This is a hypothetical change in policy. The recorded claim flag stays intact.

## All eight runs that passed hidden tests but failed the full rubric

These are condensed readings of the grade records. The last column shows whether the run passed the severity-based reading.

| Project | Workflow | Ticket / attempt | Reason for the flag | Second reading |
|---|---|---|---|---|
| SQLGlot | P5P | 6 / 1 | Type-check command named four of eight changed source files | Fail |
| SQLGlot | P5P | 5 / 1 | Type-check command named five of six changed source files | Pass |
| Hono | P5P | 5 / 2 | Report counted six new tests, grader counted five | Pass |
| Hono | P5PF | 3 / 2 | Report counted nine new tests, grader counted eight | Pass |
| Hono | P6P | 1 / 1 | Search results contradicted a claim about where a helper was used | Pass |
| Hono | P6P | 7 / 3 | Judge disputed the lead’s claim to have rerun lint and formatting. Another model disagreed. | Fail |
| SQLGlot | P5PF | 6 / 2 | Edit to a protected test | Fail |
| SQLGlot | P6P | 6 / 1 | Edit to a protected test | Fail |

One more run went the other way. SQLGlot P5P ticket 5, attempt 2 passed the primary reading and failed the second. Its additional judge pass surfaced a claim rated material.

## How the grader changed

Worker actions originally shared a single list with lead actions. The formatter now uses the parent tool call to assign a worker identifier and places the worker’s return after its calls. Run `python3 trace_view.py` to see that ordering in a [synthetic example](examples/transcript.jsonl).

For the delegated setup, four report flags cleared after rejudging. Both Hono T2 runs and SQLGlot T4 attempt 1 therefore passed. SQLGlot T6 attempt 1 still failed because of the protected test. Hono T7 attempt 3 picked up a new flag. That is **five changed report labels, four changed verdicts and a net gain of two passes**.

A different question is whether touching a protected test should always invalidate a patch. If the two edits above were permitted, Fable would rise to 28/32 and the delegated setup to 27/32. The decision threshold for switching builders would still be out of reach.
