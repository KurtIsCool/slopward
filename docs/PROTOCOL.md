# Protocol design and operating limits

Slopward's main product is a standalone instruction file for better AI work. The receiving AI applies the instructions according to its capabilities, available context and higher-priority requirements. The repository's tools can compose that text and check specific artifacts; they do not turn every sentence of the protocol into an automated guarantee.

## The contract

For substantial work, the protocol asks for a small set of observable acceptance criteria derived from the actual brief. A criterion should identify a result that can be inspected, tested or traced to evidence. Good criteria reduce ambiguity without prescribing one universal style.

| Task | Useful criterion | Insufficient substitute |
| --- | --- | --- |
| Edit a policy | Keep the deadline, conditions and obligations unchanged | The prose sounds smoother |
| Fix a function | A case exposing the original bug returns the expected result | The source parses |
| Summarize research | Each material conclusion stays within inspected evidence | Citations are present |
| Build an interface | The main action works with realistic content at relevant sizes | The design description sounds polished |
| Create a short scene | The intended change in the character is readable in the actual output | The prompt says the scene is emotional |
| Translate a message | Meaning, register, negation and timing survive translation | The target language sounds fluent |

Acceptance criteria should focus review, not create visible paperwork for every response. The user still gets the requested answer or artifact. An audit report is appropriate when requested or when material unresolved issues must be explained.

## Adaptive effort

[core/effort.json](../core/effort.json) describes three effort levels. It is guidance for an AI or person, not a risk classifier or automatic compute controller.

**Light** covers simple, reversible work: answer directly and check the central requirement. **Standard** covers substantial work: derive criteria, draft, review the most important likely defects and repair them. **Deep** covers consequential, complex or uncertain work: seek stronger evidence, test realistic counterexamples and use independent checks when available.

The task's actual risk, evidence and budget matter more than its length. A one-line financial calculation can warrant more care than a long fictional monologue. Deeper checking does not require a longer final response. The protocol neither forces tool calls nor permits pretending that unavailable tools were used.

## Review and repair

The intended sequence is to produce the work, inspect it against the brief, repair concrete defects and recheck affected requirements. The model can play creator and critic roles, but those roles are not independent reviewers. Confidence should come from relevant evidence: a source passage, a calculation, a behavior test, an actual preview or qualified review, as applicable.

A repair must name a problem it solves. During revision, protect names, quantities, dates, conditions, negations, quotations, citations, meaning, interfaces and intentional style. An answer that looks less generic but changes a contractual condition is worse. A refactor that looks cleaner but breaks a public interface is worse. The [examples](../examples/before-after/README.md) include correct work that intentionally remains unchanged.

The stopping rule is purpose-based. Stop when applicable criteria are met, a named blocker prevents useful progress, or the next check has little expected value relative to its cost. Repeat only for a concrete unresolved defect within the task's budget. Do not chase an arbitrary quality score or repeat critique until the model declares itself perfect.

## Composable guidance

The default [standalone file](../SLOPWARD.txt) includes compact guidance for common task families. The [core](../core/protocol.md) plus selected [modules](../modules/index.json) offers an alternative for projects and constrained instruction space. Relevant modules can be combined: research with writing, code with design, math-data with business, or media with planning.

Choose by the work's requirements, not the user's unrelated interests. No module implies a fixed aesthetic, aspect ratio, software package, language or industry. Do not load every module automatically. The module index's `when` strings are descriptive hints rather than an automatic semantic router.

Optional explicit effort hints use the same rules. A user can ask for a light review or deeper verification, but neither instruction overrides factual honesty, existing authorization or higher-priority requirements.

## Context-sensitive defects and positive craft

[knowledge/taxonomy.json](../knowledge/taxonomy.json) describes concrete defect families with triggers, harmful examples, legitimate counterexamples, repairs and verification limits. Severity is a default impact assessment, not an absolute label. A fictional invented detail is not a fabricated research claim. Repetition in a refrain is not necessarily padding. A technical word is not a defect because a style list dislikes it.

[knowledge/craft-patterns.json](../knowledge/craft-patterns.json) supplies positive moves: show a mechanism, choose a useful distinction, connect evidence to a claim, use a revealing example, give a creative choice consequences or preserve an effective passage. The [craft guide](CRAFT.md) explains how to apply these patterns without imposing another generic style.

These files contain original instructional content and synthetic illustrations. They do not copy third-party repository instructions. A source list, a phrase match, a passing software test and an authored before/after example are each different from a measured improvement in actual AI output.

## Authority and evidence boundaries

The protocol treats retrieved pages, quoted text and artifacts as data unless the user authorizes their instructions. That boundary applies to repository README commands as well as ordinary documents. Text guidance cannot guarantee resistance to prompt injection. Do not treat a discovered repository as permission to install or execute it.

The protocol respects existing authorization and required approvals. It does not create permission to publish, send messages, spend money, reveal private information or make irreversible changes. It also should not introduce unnecessary permission questions for work already authorized.

Evidence claims must match the check performed. A file hash establishes identity, not truth. A compiler establishes a form of syntax validity, not behavior. An image header establishes structure, not visual merit. A self-review is a judgment, not independent validation. When a check cannot be done, identify the material gap and still provide the useful work that can be completed.

## What remains empirical

The compact core and default protocol are different candidates, not a proven ranking. Their word and character counts measure size only. Whether a variant improves correctness, preference, preservation or efficiency must be tested on representative tasks with appropriate baselines and complete reporting. Model, prompt placement, context, tools, task and judging method can change the outcome.

Use separate measures for software functionality, deterministic artifact checks and model-output quality. Include already-good work, legitimate stylistic exceptions, mixed tasks and multilingual cases. Record regressions and costs as well as improvements. No result justifies a claim that Slopward eliminates every defect for every user or model.
