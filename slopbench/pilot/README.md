# Actual-output developer trial

This directory contains real model-generated answers, separate from synthetic examples and software-test fixtures. Generation occurred on December 14, 2026 using three fresh-context collaborating agents with the inherited parent model. Each received only its condition's protocol and the same 24 tasks. Tools were limited to reading that packet and writing the answer JSON; there were no task-solving tool calls. The original model outputs were copied into the bound response format without rewriting their answer strings.

## Prespecified selection and bindings

`PLAN.json` records seed 114 and two selected cases per domain (24 total), the three conditions, declared environment and limitations. Selection was recorded before seeing outputs. A prepared run was recreated after a harness visibility-field schema update; the same task text and protocol bytes were asserted identical to every generating packet before importing responses. No new answers were inferred or synthesized during that conversion.

`run/` holds the exact prepared jobs, task snapshot and manifest. `corpus-used.json` is the original full corpus, preserved before correcting grading defects. `responses.json` has all 72 actual answers, model/settings bindings, provenance, explicit deviations and null unmeasured cost fields. `constraints-report.json` preserves the original deterministic evaluation.

Each blind-review directory contains the randomized pairs, template, completed model judgments and assignment mapping. Mapping files reveal labels and must be withheld from reviewers until judgments are locked. In this published developer record they are available for audit; the filename itself is not access control. The two report files retain raw review outcomes.

## Outcome and limitations

Every condition passed 24/24 declared observable checks. Baseline vs v5 produced 24 model-rated ties. V4 vs v5 produced 23 ties and one preference for v4, driven by a rubric requiring an unrequested derived percentage. This is a grader defect, not evidence of a v5 quality regression. The independent corpus audit and corrections are recorded in `../ERRATA.md`. Original responses and grades remain unchanged.

This was a single inherited model, public convenience tasks, one shared-context batch per condition, no repeated sampling, unavailable provider settings/telemetry, and same-family model reviewers. Those deviations are retained and excluded from paired causal/effect estimates. No human preference, cross-model improvement, cost saving or universal efficacy claim is supported. The user-facing release report interprets the trial as an end-to-end exercise with a ceiling effect and a useful grader review.

To reproduce the recorded constraint report from frozen task snapshots:

```bash
python slopward.py bench evaluate slopbench/pilot/run slopbench/pilot/responses.json --output reproduced-constraints.json
```

Use a different fresh run directory and the corrected current corpus for future experiments. Do not overwrite this historical evidence or describe its public validation tasks as an independent holdout.
