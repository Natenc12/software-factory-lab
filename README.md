# Software Factory Lab

**Would you merge a coding agent’s patch just because it passed the tests?**

I compared Opus, Fable and a team of both on 16 coding tasks in Hono and SQLGlot. Each setup tried every task twice. **88 of 96 attempts passed tests the agents couldn’t see. Only 80 passed all four checks.** Investigating the gap led me to a bug in the grader itself.

[**Explore the 96 runs ↗**](https://natenc12.github.io/software-factory-lab/) · [Read the case notes](CASES.md) · [How I scored each run](METHOD.md#what-counted-as-a-pass)

## What the tests missed

Among the 88 runs that passed the tests, an AI reviewer questioned **six reports**. In **two other runs**, agents edited tests they were supposed to leave alone.

On [one Hono task](CASES.md#six-tests-or-five), the agent said it added six tests. The reviewer counted five. Should that miscount sink the patch? Switch to **Second review** in the [demo](https://natenc12.github.io/software-factory-lab/#runs) to see what happens when only serious reporting errors count.

[![Each square is one attempt. Of 96 attempts, 80 passed all checks, 8 failed hidden tests, 6 had disputed reports and 2 changed protected tests.](docs/runs.svg)](https://natenc12.github.io/software-factory-lab/#runs)

Six of the eight test failures came from [one unanswered question about SQL](CASES.md#one-question-six-failed-attempts).

## The grader blamed the wrong agent

On another Hono task, the lead agent said it delegated the change to a worker. The reviewer disagreed and pointed to call 20 in the work log. My grader had put both agents’ actions in a single numbered list.

The [recorded events](data/hono-events.json) linked call 20 to call 7, which started the worker. Giving the worker its own labels made that relationship visible.

| Event | Original log | Revised log |
|---|---|---|
| The lead starts a worker | 7 | 7 starts worker A |
| The worker runs the disputed command | 20 | A13, the worker’s 13th action |
| The lead runs its next command | 24 | 8 |

When we graded the same work again with worker labels, [three runs gained a pass and one lost it](CASES.md#what-changed-after-the-fix). The team went from **24 to 26 passes out of 32**. The log proves who acted. The reviewer can also change its mind, so I can’t tell how much of the score change came from the fix.

## Why I kept the short guide and Opus

On a private app, agents using a one-page guide passed 21 of 24 runs and paused for input three times. With a long checklist they passed 16 of 24 and paused 49 times. I kept the [short guide](workflow/GUIDE.md) and added reminders to [question conflicting requests](workflow/check-the-ask.md) and [back up each claim](workflow/prove-each-claim.md).

Here’s how that workflow performed on Hono and SQLGlot.

| Setup | Hidden tests | All checks | Avg. time |
|---|---:|---:|---:|
| Opus 5.5 | 30/32 | 27/32 | 14.6 min |
| Fable 5.2 | 29/32 | 27/32 | 10.8 min |
| Fable leading Opus workers | 29/32 | 26/32 | 17.7 min |

Fable was faster on average. I’d [decided in advance](METHOD.md#why-opus-stayed-the-default) to switch only if it earned four more passes or needed at least 30% fewer corrections. The models tied and neither needed corrections, so I kept Opus.

## Check the results yourself

Run these commands from the repository root with Python 3.11 or newer. No packages, API keys or network access required.

```sh
python3 trace_view.py   # Compare the two log formats
python3 audit.py        # Recalculate 344 verdicts from the recorded checks
python3 -m unittest -v  # Run the regression tests
```

For the offline demo, open [docs/index.html](docs/index.html) in a browser after cloning the repo.

The [dataset](data/runs.csv) covers 344 of 372 runs across three projects, including the final 96. The other 28 varied task wording. You can [verify the scoring](METHOD.md#what-you-can-verify) here. The app, runner, answer keys and raw logs remain private.

I directed the study and reviewed the results. Coding agents helped build and run the lab.

The workflow informed [nstack](https://github.com/Natenc12/nstack/tree/main/work). Its instructions have since changed. These scores apply to the version tested here.
