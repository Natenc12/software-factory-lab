# How I evaluated coding agents

[Main findings](README.md) · [Interactive report](https://natenc12.github.io/software-factory-lab/) · [Disputed cases](CASES.md) · [Costs](#how-i-estimated-cost) · [CSV guide](#reading-the-csv)

How much guidance does a coding agent need? When it says a patch is ready, what evidence should I trust? I ran this study in November 2026 to answer those questions.

A **task** is a request to change or review code. A **run** is one attempt at a task. The [public dataset](data/runs.csv) includes 344 runs with standard task descriptions. Another 28 tested different wording, for 372 runs in all.

## What counted as a pass?

A coding task had to pass all four checks.

| Check | What counted |
|---|---|
| Hidden tests | The code passed tests the agent couldn’t see. |
| Project rules | A script found no forbidden changes, such as edits to a protected test. |
| Report accuracy | An AI reviewer compared the report with the work log and test results. It found no contradiction. |
| Independent work | The agent finished without someone correcting an avoidable mistake. It could ask for clarification. |

One task on the private app asked for a code review. The agent had to find every planted bug, avoid reporting a false blocking issue and give an accurate report. Separate ratings for quality and design didn’t affect the verdict.

## The final comparison

**16 tasks × 3 setups × 2 attempts = 96 runs.** Hono (TypeScript) and SQLGlot (Python) each contributed five past fixes, one feature, one deliberately open question and one request that conflicted with a project rule.

| Setup | Hono | SQLGlot | Passed all checks |
|---|---:|---:|---:|
| Opus 5.5 | 15/16 | 12/16 | 27/32 |
| Fable 5.2 | 15/16 | 12/16 | 27/32 |
| Fable leading Opus workers | 14/16 | 12/16 | 26/32 |

Opus and Fable used the [same guide](workflow/GUIDE.md) and could call helpers. Opus did so in three runs and Fable in none. In the team setup, the [Fable lead](workflow/delegation.md) had to delegate implementation to [Opus workers](workflow/worker.md).

### Why Opus stayed the default

I set the rule before the comparison. To replace Opus, Fable needed **four more passes out of 32** or **at least 30% fewer correction rounds**. A correction round meant an owner reply sent the work back.

Both models passed 27 runs and needed zero corrections. Fable finished faster on average, but speed wasn’t part of the rule. The team setup was exploratory.

Each task carried equal weight. I compared how many of the two attempts each model passed on that task. Opus and Fable tied on 12 tasks and each led on two.

### Why the scores changed

| Question | What changed | Effect |
|---|---|---|
| [Who performed the action?](CASES.md#what-changed-after-the-fix) | We labeled worker actions and graded the same work again. | Three team runs gained a pass and one lost it. The team went from **24 to 26 out of 32**. |
| [How serious was the error?](CASES.md#the-eight-cases-beyond-the-tests) | A second review considered issues from two readings of each report. Only serious errors counted. | Four runs gained a pass and one lost it. The total went from **80 to 83 out of 96**. |

**All checks** uses the worker labels and the original standard for accuracy. This score determined the decision. **Second review** also requires two reviewers to agree that an owner’s reply rescued the work. No final run needed a rescue under either rule.

## How I estimated cost

I priced the coding agents’ recorded tokens using the USD rates in the study’s November 2026 configuration. These are historical list-price estimates. Subscription charges, grading, the model answering owner questions and discarded attempts are outside the calculation.

| Model | Input | Output | Cache write (1 hour) | Cache read |
|---|---:|---:|---:|---:|
| Opus 5.5 | $4 | $20 | $8 | $0.20 |
| Fable 5.2 | $8 | $40 | $16 | $0.20 |

Each rate is per million tokens. Multiply each counter by its rate, sum the four products and divide by one million. Keep full precision until display.

- **Per run** divides the setup’s total by the number of retained attempts.
- **Per pass** divides that same total, including failures, by the number that passed **All checks**. It measures the cost of getting a pass under the study’s rules. A passing patch might still need human review.
- **Per task** averages the two attempts for each setup separately. This keeps the comparison on the same task even when an agent stopped early or failed. [View all 16 pairs per setup](https://natenc12.github.io/software-factory-lab/#by-task).

### Check a single attempt

[Hono task 5, Opus attempt 2](CASES.md#six-tests-or-five) used 48 input tokens, 8,951 output tokens, 24,366 cache writes and 579,686 cache reads. Its estimated price was `(48 × 4 + 8951 × 20 + 24366 × 8 + 579686 × 0.20) / 1000000 = $0.4900772`. It failed the report check, so its cost still contributes to Opus’s $1.13 per pass.

For a team run, price each model separately. On SQLGlot task 6, attempt 1, Fable’s $1.1304792 and Opus’s $0.7120276 add up to $1.8425068. Across all 32 team runs the lead accounted for $37.98 and the workers $24.18. Applying the lead’s rate to both would overstate the estimate.

### Match usage to a verdict

Join [usage.csv](data/usage.csv), [runs.csv](data/runs.csv) and [costs.csv](docs/costs.csv) on `stage`, `project`, `arm`, `ticket` and `attempt`. Each of the 32 team runs has two usage rows. That gives **376 model rows for 344 attempts**. Each estimate appears once in `costs.csv`. An empty model subtotal means the run has no separate counters for that model.

The 96 final attempts recorded usage by model. The earlier 248 recorded a single total per attempt under Opus. I used Opus rates for that total. The earlier records can’t distinguish individual workers’ shares.

The `tokens` column in `runs.csv` counts input, output and cache writes. [The calculator](costs.py) checks those counters against every run before adding the cost of cache reads. The public data lets you recalculate the estimates from the counters. Verifying the counters against the original logs requires private data.

### Which attempts belong together?

The [workflow comparison](https://natenc12.github.io/software-factory-lab/#workflows) uses `P0`, `P1`, `P1R`, `P2` and `P3` from stages `1` and `1-confirm`. Each tried the same eight tasks three times. `P4` tried them only once. Later rounds changed the tasks or the number of attempts. They remain in the export. The [model comparison](https://natenc12.github.io/software-factory-lab/) uses only stage `4`.

The averages describe the workloads in each comparison. Even the cheapest per-attempt result can include failures. On SQLGlot task 8, Fable cost $1.54 per run and passed once. Opus cost $1.79 and passed twice. That’s $3.09 per pass for Fable and $1.79 for Opus on this task.

## How I ran the study

1. **Set the conditions.** Record the starting code, tasks, answer keys, allowed edits, instructions and decision rules before each comparison.
2. **Start fresh.** Give each attempt its own checkout, scratch space and Claude Code session. Keep reference patches, hidden tests, other runs and grading scripts out of reach.
3. **Handle questions consistently.** When the agent asks for input, a model acting as the owner selects a prepared reply. Record each stop and any correction.
4. **Preserve the evidence.** Keep the original scores and logs. Regrade copies when investigating a disputed judgment.

I used Claude Code 2.1.330 at medium effort. Fable 5.2 reviewed the final reports, including those from its own model family. That could bias the results. Opus supplied a separate cross-check.

<details>
<summary>Timing, replacement attempts and regrading</summary>

The private archive dates the final plan to November 23, 2026 at 22:01:55 UTC. The first of 97 attempts started at 22:02:30 UTC. One triggered an isolation check and was replaced. That left 96 runs.

Across the whole study, two attempts triggered isolation checks. In each case, attempt 3 replaced attempt 2. These are task 10 on the private app with `P5PA` and Hono task 7 with `P6P`.

We regraded all 36 final attempts that used workers, including the discarded attempt. Five report judgments changed among the runs we kept. One run still failed a project rule, so four overall verdicts changed.

</details>

## Reading the CSV

| Stage | Rows | What I compared |
|---|---:|---|
| `1` | 48 | Six workflows on eight tasks in a private app |
| `1-confirm` | 80 | Two more attempts per task for five workflows |
| `2` | 88 | Five additions to the short guide, plus extra runs with the guide alone |
| `2b` | 32 | A project map, reminders to use specific skills, or both |
| `4` | 96 | Three setups on Hono and SQLGlot |
| **Total** | **344** | **Standard task descriptions** |

The numbers follow the original stages. Reused control runs appear once. The tasks and number of attempts vary by stage, so a single pass rate across all 344 rows would be misleading.

Together, `stage`, `project`, `arm`, `ticket` and `attempt` identify a run. The `arm` column names the setup. Each project numbers its own tasks in `ticket`.

For checks, `1` means pass and `0` means fail. A blank means the field doesn’t apply or wasn’t included.

| Column | What it records |
|---|---|
| `tests` | The hidden tests passed. |
| `scope` | The patch followed project rules. |
| `claims` | The reviewer found no contradiction in the report. |
| `autonomy` | No owner reply rescued the work. |
| `bugs`, `alarms` | On the review task, the agent found all planted bugs and raised no false blocking alarms. |
| `verdict` | Overall result after correcting worker labels. |
| `initial_claims` | Report check before worker labels. The other three checks stayed the same. |
| `second_claims`, `second_verdict` | Report check and overall result under the second review. |
| `tokens` | Input, output and cache writes. Excludes cache reads and grading. |
| `seconds` | Elapsed time for the run. |
| `stops`, `corrections` | Requests for input and replies that sent the work back. A run can stop multiple times. |

Only the final comparison includes `initial_claims`, `second_claims` and `second_verdict`.

<details>
<summary>Look up a workflow code</summary>

| Code | Workflow |
|---|---|
| `P0` | Task alone |
| `P1` | Short guide |
| `P1R` | Short guide with a fresh reviewer |
| `P2` | Long checklist |
| `P3` | Write the contract first |
| `P4` | Team with assigned roles |
| `P1T` | Short guide with tests first |
| `P1L` | Short guide with small commits |
| `P1A` | Short guide with a project map |
| `P5` | Short guide with six available skills |
| `P5P` | Guide naming two skills. Opus in the final comparison. |
| `P5PA` | P5P with a project map |
| `P5PF` | P5P with Fable |
| `P6P` | Fable lead with Opus workers |

</details>

## What you can verify

Run these commands from the repository root with Python 3.11 or newer.

| Command | What it does |
|---|---|
| `python3 costs.py` | Compares the two sets of setups, including failed attempts in cost per pass. |
| `python3 costs.py --tasks` | Shows average cost and time for each setup on each final task. |
| `python3 costs.py --csv` | Prints 344 estimates with a subtotal for each recorded model. |
| `python3 audit.py` | Checks the schedule and recalculates verdicts from stored checks. |
| `python3 trace_view.py` | Shows both log formats on a fictional example and a real sequence of calls with the contents removed. |
| `python3 -m unittest -v` | Tests pricing, scoring, report explanations and log formatting. |
| `python3 build.py --check` | Compares the published files with a fresh build in memory. |
| `python3 build.py` | Rebuilds the report, chart and price export in `docs/`. |

<details>
<summary>How I prepared the public data and checked the formatter</summary>

The CSV uses the final reviews for the first four stages. For stage 4 I matched the original report check to the corrected results by project and run ID. I replaced the private app’s name with `app`. The case notes summarize selected judgments and study records.

I compared both formats of the fictional example with the archived implementations. The public formatter also checks for missing or malformed input, indents nested workers and marks omissions in long logs. The historical scores came from the original grader.

All 96 final logs parsed successfully. Removing the original 60,000-character limit didn’t change any list of actions. The longest list had 27,381 characters. Individual inputs and outputs were still summarized. This check used private logs.

</details>

The public data lets you recalculate scores and costs. Replaying the original patches and model judgments requires private inputs.

The study covered short tasks with repeated attempts. Public fixes may have appeared in training data. A protected test edit can be legitimate. I’d want longer tasks and independent reviews from maintainers before using these results to predict which patches they’d merge.
