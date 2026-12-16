# Software Factory Lab

**What does a passing patch cost?**

I gave three coding setups the same 16 tasks in Hono and SQLGlot. Each tried every task twice. **Opus and Fable both passed 27 of 32 runs.** At the study’s list prices, Opus cost 30% less per pass. Fable finished 3.8 minutes faster per run on average.

[**Explore the results ↗**](https://natenc12.github.io/software-factory-lab/) · [Why eight runs failed review](https://natenc12.github.io/software-factory-lab/#review) · [Check the math](METHOD.md#how-i-estimated-cost)

| Setup | Passed all checks | Est. cost / run | Est. cost / pass | Avg. time |
|---|---:|---:|---:|---:|
| Opus 5.5 | 27/32 | $0.95 | **$1.13** | 14.6 min |
| Fable 5.2 | 27/32 | $1.37 | $1.62 | **10.8 min** |
| Fable leading Opus workers | 26/32 | $1.94 | $2.39 | 17.7 min |

Cost per pass includes failed attempts. For Opus, that’s $30.49 across all 32 attempts divided by 27 passes. I estimated costs from [recorded tokens](data/usage.csv) at November 2026 list prices. Actual bills depend on the plan.

[Compare the tasks individually](https://natenc12.github.io/software-factory-lab/#by-task). Averaging each pair of attempts, Opus cost the least on 15 of 16 tasks. Fable was fastest on all 16. The exception on cost was a request to add a required package. Fable’s cheaper attempt broke a project rule. Opus passed both times.

## What counted as a pass?

A patch had to pass hidden tests, follow project rules, come with an accurate report and need no corrective intervention. The agents could ask questions.

**88 of 96 attempts passed the hidden tests. Only 80 passed all four checks.** An AI reviewer questioned six reports. In two other runs, agents edited tests they were supposed to leave alone.

[![Each square is one attempt. Of 96 attempts, 80 passed all checks, 8 failed hidden tests, 6 had disputed reports and 2 changed protected tests. The last column shows estimated dollars per pass.](docs/runs.svg)](https://natenc12.github.io/software-factory-lab/#runs)

On [one Hono task](CASES.md#six-tests-or-five), the agent said it added six tests. The reviewer counted five. Should that miscount sink the patch? In the [run explorer](https://natenc12.github.io/software-factory-lab/#runs), switch to **Second review** to see what changes when only serious reporting errors count.

Six of the eight hidden-test failures came from [one unanswered question about SQL](CASES.md#one-question-six-failed-attempts).

## The grader blamed the wrong agent

On another Hono task, the lead agent said it delegated the change. The reviewer disagreed and pointed to call 20 in the work log. My grader had put both agents’ actions in a single numbered list.

The [recorded events](data/hono-events.json) linked call 20 to call 7, which started the worker. [Giving the worker its own labels](https://natenc12.github.io/software-factory-lab/#grader) made that relationship visible.

| Event | Original log | Revised log |
|---|---|---|
| The lead starts a worker | 7 | 7 starts worker A |
| The worker runs the disputed command | 20 | A13, the worker’s 13th action |
| The lead runs its next command | 24 | 8 |

When we graded the same work again with worker labels, [three runs gained a pass and one lost it](CASES.md#what-changed-after-the-fix). The team went from **24 to 26 passes out of 32**. The log proves who acted. The reviewer can also change its mind, so I can’t tell how much of the score change came from the fix.

## Why I kept the short guide and Opus

In an [earlier comparison](https://natenc12.github.io/software-factory-lab/#workflows) on a private app, five workflows each tackled the same eight tasks three times. The [one-page guide](workflow/GUIDE.md) had the most passes and the lowest estimated cost.

| Workflow | Passed | Est. cost / run | Est. cost / pass | Stops for input |
|---|---:|---:|---:|---:|
| Short guide | 21/24 | $1.14 | $1.30 | 3 |
| Task alone | 17/24 | $1.27 | $1.80 | 4 |
| Guide + reviewer | 19/24 | $1.70 | $2.15 | 4 |
| Contract first | 20/24 | $2.64 | $3.17 | 31 |
| Long checklist | 16/24 | $2.33 | $3.50 | 49 |

A run could pause more than once. I kept the guide and added reminders to [question conflicting requests](workflow/check-the-ask.md) and [back up each claim](workflow/prove-each-claim.md). The tasks changed for Hono and SQLGlot, so compare costs **within** each table.

I’d [decided in advance](METHOD.md#why-opus-stayed-the-default) to switch from Opus to Fable only if Fable earned four more passes or needed at least 30% fewer corrections. The models tied and neither needed corrections. Cost and speed were separate observations.

## Check the results yourself

From the repository root, use Python 3.11 or newer. No packages, API keys or network access required.

```sh
python3 costs.py          # Compare models and workflows
python3 costs.py --tasks  # Compare cost and time on each of the 16 tasks
python3 audit.py          # Recalculate 344 verdicts from recorded checks
python3 trace_view.py     # Compare the two log formats
python3 -m unittest -v    # Run the regression tests
```

Open [docs/index.html](docs/index.html) in a browser after cloning the repo for the offline report. The [per-run estimates](docs/costs.csv) are also available with `python3 costs.py --csv`.

The [dataset](data/runs.csv) covers 344 of 372 runs across three projects. The other 28 varied task wording. You can [verify the scoring and pricing](METHOD.md#what-you-can-verify) here. The app, runner, answer keys and raw logs remain private.

I directed the study and reviewed the results. Coding agents helped build and run the lab.

The workflow informed [nstack](https://github.com/Natenc12/nstack/tree/main/work). Its instructions have since changed. These scores apply to the version tested here.
