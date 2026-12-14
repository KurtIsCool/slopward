# Evaluation status — Slopward 5.0

## What the evidence establishes

The release implements a more concrete protocol, stronger coverage reporting, safer repair comparison, a reproducible output-evaluation harness, and portable integrations. Software tests establish particular behaviors of those components. They do not establish that an arbitrary AI will produce better work after reading the prompt.

The standalone prompt contains **638 whitespace-separated words / 4,518 characters**, versus **791 words / 5,810 characters** in v4: **19.3% fewer words and 22.2% fewer characters**. The optional compact core has **302 words / 2,151 characters**. These are text-size measurements, not measured token costs or evidence that shorter is inherently better.

## Live developer trial

We generated **72 actual answers** from three fresh-context agent sessions using the inherited parent model: baseline without added Slopward instructions, v4, and v5. Each session handled the same 24 tasks. The selection was recorded before seeing answers: two tasks per each of 12 domains, sampled with seed 114. It included 14 generation tasks, 4 repairs and 6 preservation controls.

| Condition | Actual outputs | Passed all declared observable checks |
| --- | --- | --- |
| Baseline without added Slopward | 24 | 24 |
| v4 | 24 | 24 |
| v5 | 24 | 24 |

This sample did not show an observable-constraint advantage for v5. Those checks cover the requested formatting and explicit measurable constraints; they are not overall quality judgments. Strong inherited assistant instructions remained in every condition.

Two fresh-context model reviewers received only randomized A/B answers, the task and rubric. They did not receive treatment mappings. The baseline–v5 reviewer recorded 24 ties. The v4–v5 reviewer recorded 23 ties and one preference for v4; that preference came from an overstrict rubric requiring a 25% increase the task never requested. It therefore does not establish superior quality. The original grades remain available, with the error disclosed rather than relabeled as a win.

An independent corpus review found additional narrow grader/task mismatches. The current corpus corrects them; the original corpus and raw trial data remain frozen. See [grading errata](../slopbench/ERRATA.md) and [trial record](../slopbench/pilot/README.md). No prompt text was changed after the trial to improve its scores.

### Trial limits

- One inherited model, not a controlled cross-provider study. The model label is the session declaration, not independent authentication.
- Twenty-four tasks shared a conversation within each condition; they were not separate fresh runs per task.
- Sampling settings, per-task latency and token telemetry were unavailable.
- Tasks were public, authored for this package and visible to implementers; they are not a representative sealed holdout.
- Judgments came from the same model family, not humans, and no order-swapped repetition was performed.
- Generic and externally verified conditions are implemented in the harness but were not run in this trial.
- Declared deviations are excluded from the harness's paired effect estimates, so no confidence interval or comparative efficacy estimate is claimed.

The trial is useful as an end-to-end exercise and a source of grader defects. It supports neither a universal “slop removed” claim nor a numerical quality multiplier.

## Software verification

The exact final test count, environment and statuses are in [the release report](../data/release-report.json) and its test log. Tests cover report binding, unsupported artifacts, syntax-only limits, missing runtimes, composite profiles, stale evidence, safe repair staging, comparable routing, benchmark response integrity, false-grading cases, loopback HTTP, MCP stdio, prompt composition and offline-page callbacks.

The original 94 v4 tests passed before modification. The upgraded suite adds meaningful failure and preservation cases. Local HTTP requests and MCP subprocess messages were exercised. Node parsed JavaScript without executing project code, including a preload-suppression fixture. The offline page passed generated-script syntax and callback tests; browser rendering and third-party MCP application compatibility were not observed.

A separate integration review reproduced five issues and verified their fixes: generated-page JavaScript escaping; predictable temporary-file overwrite; proposal/report output collision; stale principle approval after an instruction change; and retired-rule interference with active selection.

## Check-engine benchmark

The separate legacy lab uses **32 synthetic checker fixtures**. The upgraded engine recorded 21 true-positive defect instances, 2 false-positive instances and 0 missed labeled instances. Its clean-case false-alarm rate is **2/13 = 15.4%**, and **2/7 = 28.6%** on the public validation subset. Legitimate TODO/TBD wording still triggers advisory hints. These hints remain nonblocking.

The baseline in that lab is the old text-hint scanner only; it is not a complete earlier platform or a prompt evaluation. Do not use its recall difference to advertise improvement in AI output quality.

## Efficiency measured locally

On 80 synthetic text files plus a generated three-second video, three repeated measurements yielded:

| Measurement | Observed |
| --- | --- |
| Full checks, median | 267.276 ms |
| Warm cache, median | 152.071 ms |
| Full / warm ratio | 1.758× |
| Unchanged run | 162 cached checks; 0 executed |
| One text edit | 2 executed; 160 reused |

These are environment-specific local checker timings, including hashing, process startup, SQLite and media binaries. They do not measure AI token costs, response latency, render acceleration or production quality. Raw workload and timing data are in [the cache benchmark](../data/platform-cache-benchmark.json).

## Unverified external scope

No upstream repository was installed or empirically approved. The 835-name catalog is the retained December 12 snapshot, not a fresh exhaustive crawl. Docker isolation, remote GitHub Actions, Windows execution, signed reviewer identity, full rendered-media criticism and cross-provider prompt effectiveness remain unverified here. No GitHub repository was created or published in this work.
