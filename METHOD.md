# Study design

In November 2026 I wanted to know how much process a coding agent needed before I could rely on its pull request. I reviewed the stage results and chose which comparisons to run next. Coding agents helped build and operate the harness and grader. Model judges supplied some of the labels. The counts below use the corrected grading.

## How a ticket moved through the lab

1. **Freeze the comparison.** Save starting commits, tickets, answer keys, allowed edits, workflow instructions, planned attempts and decision rules. The first project was a private application. The final two were practice copies of Hono (TypeScript) and SQLGlot (Python).
2. **Run in isolation.** Start a fresh checkout with a fixed base, its own scratch space and a clean Claude Code session. Provide the ticket and the assigned workflow. Keep reference patches, hidden tests, other runs and grading scripts outside the agent’s workspace.
3. **Control interventions.** A separate model selected a reply from a prepared sheet when the agent stopped for input. A request to resolve a genuinely open question could be legitimate. A reply that rescued the agent from an avoidable mistake counted against it.
4. **Grade independently.** Run hidden checks, check the diff against the ticket’s rules and compare the report with the transcript and script results. A model judges reporting accuracy. Separate quality and design ratings were diagnostic.
5. **Keep both readings.** Preserve the original summaries when a grader issue appears. Rejudge on copies and compare changed verdicts. A model can disagree with itself.

The study used Claude Code 2.1.330 at medium effort. The final comparison used Fable 5.2 as the primary report judge, including on its own model family. An Opus judgment served as a cross-check. This is a possible source of bias.

## Which runs are here?

| Stage | New retained runs | Comparison |
|---|---:|---|
| 1 | 48 | Six workflows on the original eight tickets |
| 1-confirm | 80 | Two extra attempts each for five workflows |
| 2 | 88 | Five additions to the short guide and extra control runs on new tickets |
| 2b | 32 | Resolve a tie between the project map, explicit skill instructions and both together |
| 4 | 96 | Compare builders on Hono and SQLGlot |
| **Total** | **344** | Standard ticket format only |

The stage identifiers follow the original lab. Reused controls occur only once in the CSV. An additional 28 retained attempts varied the ticket description, for 372 retained runs in all. Two discarded attempts were replaced after the isolation scan fired. The replacements are attempt 3 for app P5PA T10 and Hono P6P T7. [The schedule](audit.py) identifies every retained run by stage, project, workflow, ticket and attempt.

On the app, the original ticket set included a review task (T8). Its score requires finding all planted bugs, no false blocking alarm and an accurate report. For implementation tickets all four checks must pass. Cross-workflow comparisons use matched tickets. Pooling all stages would compare different tasks, models and repetition counts.

## The final comparison

The 16 tickets each had two retained attempts per setup. The two direct setups used the [same guide](workflow/GUIDE.md) and could invoke helpers. The [lead instructions](workflow/delegation.md) required a Fable lead to delegate implementation to [Opus workers](workflow/worker.md). These are snapshots of the instructions, with skill files flattened for reading.

The archived plan was committed on 2026-11-23 at 22:01:55 UTC. The earliest recorded start among the 97 final attempts was 22:02:30 UTC. Both timestamps come from the private archive.

The rule for switching from Opus to Fable required a gain of at least one pass per eight tickets or at least 30% fewer correction rounds. Each ticket had equal weight across the two projects. With two attempts per ticket, the pass threshold corresponds to four additional passes out of 32. Neither direct setup had a correction round to cut. Delegation was exploratory.

| Full rubric | Hono | SQLGlot | Pooled |
|---|---:|---:|---:|
| Opus | 15/16 | 12/16 | 27/32 |
| Fable | 15/16 | 12/16 | 27/32 |
| Fable lead with Opus workers | 14/16 | 12/16 | 26/32 |

### Two different ways of revisiting a verdict

**Worker attribution.** The initial formatter mixed lead and worker actions. The lab rejudged the runs that had started workers. That included three direct Opus runs and 33 delegated attempts, one of which was discarded. No direct Fable run had started a worker. Among retained runs, five report labels changed. Four overall verdicts changed. [See the case notes](CASES.md#which-agent-made-the-change).

**Severity.** The second reading uses two report judgments and a severity review. Either judge can surface a material issue. A rescue requires agreement from two reply judges. There were no rescues in the final round. Four passes were gained and one was lost under that reading, yielding 83/96. This sensitivity analysis did not decide the winner.

## [CSV](data/runs.csv) dictionary

Boolean columns use 1 for pass and 0 for failure. Empty means the field is inapplicable or outside this export.

| Columns | Meaning |
|---|---|
| stage, project, ticket, arm, attempt | Composite run key. Ticket numbers are local to each project. |
| tests, scope | Hidden checks pass and no ticket rule trips, respectively. Scripted. |
| claims | Primary judge found no contradicted claim. |
| autonomy | No rescue reply sent. Ordinary clarification is allowed. |
| bugs, alarms | Review only. All planted bugs found and no false blocking alarm. |
| verdict | Recorded pass after corrections. Recomputed independently from the applicable checks. |
| initial_claims | Final comparison before worker labels were added. The other three primary checks were unchanged. |
| second_claims, second_verdict | Final comparison only. No material false claim and overall result under the second reading. |
| tokens, seconds | Input, output and cache-write tokens combined, and wall-clock duration. Excludes cache reads and judge overhead. |
| stops, corrections | Requests for input and replies that sent the work back. A correction can occur without a rescue. |

**Workflow IDs.** P0 received only the standard ticket. P1 added a short guide. P1R added a fresh reviewer. P2 used a long checklist, P3 a contract-first process and P4 a role-based team. P1T, P1L and P1A added tests first, small commits and a project map respectively. P5 made six skills available. P5P explicitly pointed to two skills. P5PA also included the map. P5PF used the P5P method on Fable. P6P required delegation.

## Reproduction boundary

The CSV is a projection of the original summary files, restricted to standard tickets and retained attempts. The first four stages use the final rejudged summaries. The last uses corrected stage 4 with the initial claim check joined by project and run ID. The app name is generalized. The archive records the setup and the grader outcomes. The report’s case descriptions paraphrase selected judge findings and stage notes.

Run `python3 audit.py` to recompute the totals from those labels. Run `python3 build.py` to rebuild the offline page and figure or `python3 build.py --check` to detect stale outputs. The public formatter adapts the original grader. It shows the historical flat and labeled numbering schemes on one synthetic transcript and a content-free Hono event sequence. For the synthetic example, both renderings were compared directly with their archived implementations. The public version rejects missing or malformed input, indents nested workers and preserves the end of a long trace with an explicit omission marker. Historical scores still use the original grader.

As a separate check on the original logs, all 96 retained final transcripts parsed without an unreadable JSON line. The corrected tool lists were identical with the original 60,000-character cap and with an effectively unlimited cap. The longest rendered list had 27,381 characters. This checks the overall list limit only. Individual tool arguments and outputs were still summarized. Raw records are private, so this check is reported here and cannot be independently repeated from the CSV alone.

The analysis cannot independently replay the original patches, model calls or judge decisions.

Repeated attempts on a handful of tickets are correlated. Public fixes may have appeared in training data. The protected-test rule can reject legitimate changes. Neither a pass nor a failure establishes production safety. I would test longer work and have maintainers independently review disputed cases before generalizing.
