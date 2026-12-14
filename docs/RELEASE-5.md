# Slopward 5.0 — release and implementation report

**Date: December 14, 2026**

Slopward is now a simpler public-facing quality protocol with more rigorous optional tooling behind it. The everyday action stays the same: give an AI the standalone file, then supply a task or draft. The release implements the audit's core product, evaluation, preservation, coverage, repair, knowledge and integration changes.

It does not establish a universal numerical improvement in AI output. The actual trial found a ceiling on the checked constraints and exposed grading defects, which were corrected transparently. That distinction is part of the product's quality standard.

## Start with one file

Open `SLOPWARD.txt`, paste or attach the full contents, and add your task. `SLOPWARD.md` contains identical text; use either copy. `START.html` provides an offline copy/download interface and optional module selection inside the extracted package.

For editing:

> Apply Slopward to this draft. Preserve my meaning and voice. Return the improved draft.

For new work:

> Use Slopward for this task: [what you need].

No Python, account or installation is needed for the prompt. It can guide a model's behavior, but it cannot grant unavailable tools, permanently install itself, verify unseen files or guarantee perfect output.

## What changed in the protocol

The default was reduced from **791 to 638 words**, while making its actions more concrete. Its **4,518 characters** are **22.2% fewer** than v4's 5,810. A **302-word / 2,151-character compact core** is available for contexts where the full domain guidance is unnecessary. These counts measure text size, not token savings or quality gain.

The protocol now follows a specific sequence:

1. Establish the intended result and observable completion criteria.
2. Match effort to the task and cost of likely failures.
3. Produce useful specifics and deliberate creative choices.
4. Check the actual deliverable against the request.
5. Repair concrete defects while protecting previously correct work.
6. Return the result with only material assumptions or gaps.

Simple requests receive a quick check. Substantial work gets requirement-focused review. Consequential or uncertain work calls for stronger evidence, realistic counterexamples and independent checks when available. These are instructions for the receiving AI, not an automatic compute controller.

Preservation is explicit: keep facts, negations, numbers, citations, interfaces, meaning, voice, language, dialect and intentional style. Already-good work can remain unchanged. A common phrase, punctuation mark, technical term or layout is not automatically a defect. A second critique by the same model is not independent proof.

## General-purpose content

The package contains **11 optional modules**: writing, code, research, mathematics/data, design, media, planning, learning, translation, conversation and business. The compiler combines the compact core with explicitly selected modules, records hashes and actual character counts, rejects duplicate/unknown modules and refuses budgets that would silently truncate required instructions.

The standalone prompt already directs the receiving AI to choose relevant lenses. Ordinary users do not need to select modules or operate a router.

The content library adds:

| Material | Count | Purpose |
| --- | --- | --- |
| Contextual defect definitions | 25 | Connect a failure to its trigger, severity, context, legitimate counterexample, repair and verification limit |
| Positive craft patterns | 12 | Describe useful specificity, coherent structure, deliberate choices and other constructive moves |
| Instructional before/after examples | 18 | Show narrow repairs and explain why they help |
| Unchanged examples within that set | 4 | Demonstrate that preserving good work is a correct outcome |
| Experimental principle cards | 12 | Record original hypotheses with provenance, exceptions, conflict fields and evidence requirements |

Instructional examples are explicitly synthetic. They are not sampled model results, independent evidence of efficacy or rules to copy into every answer. The product contains no user-specific studio presets or required aspect ratio.

## Checks that state their actual limits

The engineering toolkit now reports automated scope for **every declared artifact**, alongside dimensions that remain `NOT_TESTED`. An unsupported artifact produces `NEEDS_VERIFICATION`, including in a project where other files pass.

Examples of the distinction:

| Observation | What it establishes | What it does not establish |
| --- | --- | --- |
| Python or JavaScript syntax passes | The checked parser accepted the source | Correct behavior, security, dependencies or integration |
| Text integrity passes | The file is valid, nonempty text under the configured policy | Factual support, good reasoning or preserved voice |
| JSON parses | Valid serialization with duplicate/nonfinite checks | Accurate values or application-schema compliance |
| Video decodes | The encoded stream can be decoded | Good pacing, coherent imagery, factual truth or sound quality |
| Review evidence hashes match | The evidence bytes are unchanged | The reviewer is authenticated or the review is true |

Additional changes include syntax-only JavaScript support through optional Node, stronger Markdown/RST/TXT integrity checks, rejection of overflowing JSON exponents, and composable review profiles. All selected profile hashes participate in cache and release identity. Exact shared review requirements merge once; distinct domain requirements retain their own identities.

The release process binds the artifact list, configuration, engine, runtime, profile definitions, coverage and reviewer evidence. It reruns built-in checks without the cache. Unsupported formats receive an additional nonwaivable evidence gate. A human attestation never changes an untested automated dimension into PASS.

## Repairs that can be inspected before application

The existing narrow newline repair remains a separate proposal, preserving original bytes. The new `repair-check` command accepts an externally produced candidate, stages bounded copies of declared inputs and compares before/after check results. It reports introduced and resolved findings, lost coverage, regressions and unresolved blockers.

It never applies the candidate or declares semantic improvement. A syntactically valid edit can still change meaning or break behavior; those limitations remain visible. This makes the command useful as one check within a repair workflow, with the actual diff and task-specific review still required.

Integration review also found and fixed data-integrity problems: predictable temporary writes could consume an existing file, identical proposal/report output paths could overwrite a proposal, and a changed principle could retain stale approval. Exclusive temporary creation, early output-collision checks and canonical principle bindings now cover those cases. Independent reruns confirmed the fixes.

## SlopBench: evaluate actual outputs

The new provider-independent harness supports five conditions:

- Task-only baseline, without added Slopward instructions.
- Generic quality instruction.
- Archived v4.
- Current v5.
- V5 with an explicit request for available external verification.

It exports complete jobs and imports actual responses. It binds task/corpus/prompt/model/settings/repetition identities; rejects missing, duplicated, mismatched or fabricated score records; and preserves `NOT_RUN`, errors, uncertainty and missing measurements. It never invents output provenance or executes arbitrary generated code.

The starter corpus contains **60 original tasks across 12 domains**: **36 generation, 12 repair and 12 preservation** tasks. Its **40 development and 20 validation cases are public** and visible to implementers. They are not a sealed holdout.

Observable constraints, semantic judgments, preservation, regressions, latency and token costs are reported separately. Randomized A/B packets keep assignment mappings separate. Review imports require concrete explanations, preserve uncertainty and retain missing reviews. Paired statistics exclude declared deviations; reported intervals do not turn a convenience sample into representative evidence.

### Actual trial and honest result

The release includes **72 actual agent-generated answers**: 24 tasks each for baseline, v4 and v5. Selection was recorded before reading outputs. Every condition passed **24/24 declared observable checks**.

That result does not show an advantage for v5 on those constraints. Two fresh-context model reviewers found overwhelmingly equivalent outputs. The one v4 preference came from an overly strict grading criterion that demanded an unrequested derived percentage. It is recorded as a grader defect, not a quality finding.

An independent review of all 60 task specifications found nine narrow task/grader mismatches. The current corpus corrects them, including equivalent numeric representations, unnecessary source-code whitespace constraints and optional advice mistakenly treated as mandatory. Historical task snapshots, outputs and original grades remain unchanged; `slopbench/ERRATA.md` records the corrections and hashes.

The trial used a single inherited model, batched tasks, unavailable provider sampling settings and model rather than human judges. It is an end-to-end developer exercise, not a controlled cross-model efficacy study. Generic and externally verified conditions remain unrun in this trial. No universal improvement percentage is claimed.

## Efficiency and integrations

The content-based cache reuses unchanged checks and reruns affected work. A local synthetic workload of 80 text files plus a three-second video measured:

- Full checks: **267.276 ms median**.
- Warm cache: **152.071 ms median**.
- Full/warm ratio: **1.758×**.
- Unchanged run: **162 cached, zero executed**.
- One text edit: **2 executed, 160 reused**.

This measures local checker work, not AI inference, rendering or general output quality.

Optional integration surfaces are implemented:

| Surface | Capability |
| --- | --- |
| CLI | Print/compose prompts, check artifacts, compare repairs, prepare/evaluate experiments, manage research evidence |
| Python API | Build prompt manifests, list modules, plan/check local projects |
| Loopback HTTP API | Authenticated read-only prompt/module composition; no model calls, project-file endpoint or shell execution |
| MCP stdio | Read-only module discovery and instruction composition, targeting protocol 2025-06-18 |
| CI configuration | Repository tests, generated-file freshness, corpus and knowledge validation |
| Offline page | Copy/download the prompt and compose modules without network requests |

HTTP requests and actual MCP subprocess messages were tested locally. The offline page passed generated-script syntax and callback tests, including clipboard fallback. Real third-party MCP client compatibility, browser rendering, Windows and remote CI execution were not observed here.

## Verification and remaining limits

The original **94 tests passed before changes**. The final upgraded suite passed **193 tests** in the local environment, with no failures or skips. The package includes the test log and machine-readable release report.

The separate legacy checker benchmark retains **32 synthetic cases**, with 21 detected defect instances, 2 false-positive instances and no missed labeled instances. Legitimate TODO/TBD wording still causes advisory false alarms: **2/13 clean cases overall** and **2/7 in its public validation subset**. It is not the prompt benchmark and does not justify an AI-quality improvement claim.

The retained catalog contains **835 distinct names**, including 159 curated leads and 676 additional unreviewed candidates. Six upstream README revisions have recorded inspections; **zero upstream tools are empirically approved**. The snapshot is from December 12, 2026; no fresh exhaustive crawl or repository installation is claimed.

The following still require work in their actual target environments: representative cross-provider/human evaluation, sealed independent task sets, application-specific semantic/behavioral checks, rendered-media criticism, authenticated reviewer identity, real third-party client compatibility and live Docker isolation testing. No remote GitHub repository was created or published in this task.

## Package map

| Start point | Use |
| --- | --- |
| `SLOPWARD.txt` / `SLOPWARD.md` | The everyday one-file protocol |
| `START.html` | Offline copy/download page |
| `README.md` | Short product and developer guide |
| `core/`, `modules/` | Compact protocol and optional domain guidance |
| `knowledge/` | Taxonomy, craft patterns, principle records and upstream review queue |
| `slopbench/` | Corrected task corpus, harness guidance, actual pilot evidence and errata |
| `scripts/`, `slopward_api.py` | Optional toolkit and integrations |
| `docs/` | Usage, coverage, repairs, evaluation, migration, research and roadmap |
| `data/` | Retained catalog, regenerated checker reports and release evidence |
| `tests/` | Regression tests protecting the implemented behavior |

Use the standalone prompt for ordinary AI work. Use the toolkit when you need reproducible checks, proposed-edit comparison, evidence records or controlled experiments.
