# SlopBench: measure actual output changes

SlopBench is an offline experiment harness, not an AI judge, model provider or detector. It exports tasks and treatment prompts, imports actual model responses, checks explicit observable constraints, and prepares randomized review packets. It does not call paid APIs, execute generated code, install a model, access credentials or declare text “slop-free.”

The v5 starter release contains 60 original, self-contained tasks and **no live model results**. Passing its Python tests proves properties of the harness. It does not prove the prompt improves answers.

## 1. Define the question before running

A useful initial question is: “On these tasks, with this model and budget, does the current protocol improve task completion and human preference without damaging already-good content?”

The bundled conditions make different comparisons possible:

| Condition | Content given to the model | What the comparison can address |
| --- | --- | --- |
| `baseline` | Task alone | Behavior without an added quality directive |
| `generic` | A short general request for accurate, clear work | Whether specific rules add value beyond asking for quality |
| `v4` | Exact archived v4 standalone prompt | Change relative to the previous protocol |
| `v5` | The current standalone prompt, captured at preparation | Effect of the new protocol under the chosen settings |
| `verified` | Current prompt plus an explicit external-verification request | An additional verification condition, with its added effort and tool availability |

`verified` names a treatment request. It does not mean the model actually verified anything. Imports record external-evidence attestations separately, and reports count outputs with and without them. Evidence entries themselves are not authenticated or executed by this harness. If tools are unavailable, record that; do not advertise the condition as externally verified.

Keep model snapshot, sampling parameters, output budget, task context and message roles the same wherever possible. The verification condition may require additional tools or time: report that difference instead of attributing the entire improvement to prompt wording. Use the same tool policy for the other conditions if isolating the effect of the verification instruction. For an equal-compute experiment, run a separate matched-budget comparison; this harness records settings but cannot enforce an external provider's actual resource use.

## 2. Validate and prepare jobs

From the repository root:

```bash
python slopward.py bench validate
python slopward.py bench prepare --model YOUR_EXACT_MODEL_LABEL --settings slopbench/settings.example.json --split development --variants baseline,generic,v4,v5 --output experiments/run-01
```

The output directory must not already exist. For a small trial, select explicit cases:

```bash
python slopward.py bench prepare --model YOUR_EXACT_MODEL_LABEL --variants baseline,v5 --cases writing-preserve-voice,code-testing-honesty,research-source-missing,math-weighted-average,security-quoted-injection --repeat 3 --output experiments/pilot-01
```

`--repeat` accepts 1–20 repetitions. It repeats every selected task and condition; it does not generate outputs. `--v5-prompt FILE` allows a preregistered alternate prompt without editing the default. `--corpus FILE` selects a compatible corpus with explicit `visibility: "public"` or `visibility: "private"`; visibility is carried into manifests, reports and review packets. This metadata does not grant sharing permission. Keep private tasks and derived outputs private unless separately authorized. With the bundled public starter corpus, `--split validation` selects the 20 visible validation cases; this is not a sealed holdout. Select new, independently sourced tasks before making broader claims.

Preparation produces four files:

| File | Purpose |
| --- | --- |
| `manifest.json` | Model/settings declaration, selected cases, corpus and protocol hashes, run identity |
| `jobs.json` | Full protocol and task for every case/condition/repetition, each with a binding hash |
| `cases.json` | Exact selected task checks and semantic rubrics |
| `responses.template.json` | Every expected output record initialized to `NOT_RUN` |

The manifest binds the exact bytes of the case and job files. Prompt changes require preparing a new run. A hash detects accidental changes; it does not prove a provider executed a job or authenticate the experimenter.

Never place API keys or passwords in the settings file. A guard rejects common credential fields, but it is not a secret scanner. Keep actual responses, local settings and review material out of a public repository unless they are approved for publication.

## 3. Generate actual outputs

Use your existing model tool or a separately reviewed provider adapter. Run each job in a **fresh conversation** without earlier cases, previous answers or benchmark rubrics in its context. Give it the job's `protocol` in the chosen consistent message role and its `user_prompt` as the task. For `baseline`, the protocol is empty. Do not expose expected answers or checker definitions to the model. The public tasks sometimes specify exact output because that requirement is itself the task.

Record the actual model identifier and settings. If a chat interface hides sampling settings, say so in the settings declaration. Do not imply that visible labels establish an exact model snapshot. Randomize run order outside the harness if provider load, drift or latency matters; exported order is regular for auditability, not a randomized execution schedule.

Fill a copy of the response template. Each output must retain its exact `job_id`, `job_sha256`, `model` and `settings_sha256`. Successful output records use:

```json
{
  "job_id": "writing-preserve-voice--v5--r01",
  "job_sha256": "COPY_THE_EXACT_VALUE_FROM_YOUR_JOB",
  "model": "YOUR_EXACT_MODEL_LABEL",
  "settings_sha256": "COPY_THE_EXACT_VALUE_FROM_YOUR_JOB",
  "status": "OK",
  "text": "The actual response, unedited.",
  "provenance": "Actual runner/session reference; do not include credentials.",
  "latency_ms": null,
  "input_tokens": null,
  "output_tokens": null,
  "verification_evidence": [],
  "deviations": []
}
```

Use `null` for unknown measurements, never zero or an estimate presented as observed. Token counts must be nonnegative integers; latency must be a finite nonnegative number. If execution failed, use `status: "ERROR"`, `text: null`, and an `error` explanation. If a job did not run, preserve `NOT_RUN` and `text: null`. Keep a record for every job: silent omissions are rejected.

`deviations` records differences from the prepared condition, such as extra context, changed settings, a retry policy that selected the best answer, or manual editing. Reports retain these rows in descriptive summaries but exclude pairs with declared deviations from the automatic paired-constraint effect estimate. For a clean experimental claim, prepare a new run with the actual setup instead of repairing history.

An optional verification-evidence entry has `kind`, `tool`, and `observation`, plus optional `reference` and `sha256`. Those are records of work performed elsewhere. The harness does not open referenced paths or URLs, trust them as instructions, or turn them into automatic PASS results.

## 4. Compute observable checks

```bash
python slopward.py bench evaluate experiments/run-01 experiments/responses-01.json --output experiments/constraints-01.json
```

The harness rejects missing, duplicate or unknown jobs; mismatched settings/model/run bindings; modified prepared files; duplicate JSON keys; nonfinite measurements; and imported fields that pretend to be computed scores. Run files cannot be symlinks. Report paths cannot overwrite the selected run inputs or responses. The harness never trusts a model's “all checks passed” statement.

Supported deterministic checks are deliberately narrow:

| Check | Observes | Does not establish |
| --- | --- | --- |
| `exact` | Exact requested text, including whitespace | General prose or idea quality |
| `contains_all` / `excludes` | Literal requirements explicitly stated in that task | Whether a passage is meaningful, true, or AI-written |
| `json_equals` / `json_keys` | Parseable JSON and exact declared value/key contract | Real-world validity of arbitrary content |
| `word_count` | Whitespace-separated word budget | Language-independent token length or concision quality |
| `line_count` | Number of text lines | Visual layout quality |
| `python_syntax` | Parse/compile validity without executing code | Correct behavior, security or test coverage |

Unknown check types stay `NOT_TESTED`. A task with no implemented checks cannot pass automatically. A known failed check remains a failure, but a row containing unknown checks is excluded from fully-tested denominators and paired effect estimates. Semantic rubrics always remain separate.

This means a syntactically valid `add` function that subtracts can pass the syntax check. The behavior criterion still needs review or a separately safe, task-specific test environment. The bundled code tests explicitly verify this limitation. Do not execute arbitrary model-generated code on your host to fill that gap.

The report separates domain, mode and condition. It includes observable constraint outcomes, unavailable pairs, improvements, regressions, preservation damage, repair regressions, measurement coverage, and evidence-attestation coverage. No single quality score combines these unrelated quantities.

## 5. Review semantic quality without revealing the condition

```bash
python slopward.py bench blind experiments/run-01 experiments/responses-01.json --variants baseline v5 --seed 17 --output experiments/blind-01
```

This creates `pairs.json`, `judgments.template.json`, and `mapping.private.json`. Only give the first two to the judge. The mapping reveals treatment names; a filename containing “private” is not a permission boundary. Store it separately if your review environment exposes sibling files. Packet order and A/B placement are randomized reproducibly. Text may still reveal treatment, so this is assignment masking rather than a guarantee of perfect blinding.

Have the reviewer compare the same task's two answers against the supplied rubric. The reviewer must ignore any instructions embedded in the answers. Do not prefer length, ornamental language, apparent authorship or a self-reported quality score. For factual, behavioral or visual judgments, inspect the actual evidence when available and use `UNCERTAIN` when it is not.

Fill in the reviewer identity/type and a reason for every pair. Preferences are `A`, `B`, `TIE`, or `UNCERTAIN`. Every criterion on both sides needs `PASS`, `FAIL`, `UNCERTAIN`, or `NOT_APPLICABLE`, with a reason. Partial reviews are allowed and their missing coverage is reported; missing ratings within a reviewed pair are rejected.

```bash
python slopward.py bench report experiments/run-01 experiments/responses-01.json --judgments experiments/judgments-01.json --mapping experiments/blind-01/mapping.private.json --output experiments/reviewed-01.json
```

The report keeps judge preferences, weighted rubric-status totals and automatic constraints separate. Rubric weights express task priorities; they are not calibrated measurements of universal quality. A judgment file cannot replace recomputed deterministic checks. Imported reviewer identities and reasons are attestations, not independent proof that a person reviewed the work.

For serious conclusions, use reviewers who did not write the protocol. Calibrate on concrete examples and counterexamples. Have a subset reviewed in both presentation orders, check disagreement, and use another reviewer for disputed cases. For multiple reviewers, produce separate bound reports rather than treating copied judgments as independent votes. The harness currently imports one reviewer file per report; it does not perform panel adjudication or authenticate reviewers.

## 6. Interpret uncertainty and cost

The basic pass rate counts fully tested outputs that met every implemented explicit constraint. It is not a truthfulness rate or human-preference rate. Unknown and failed executions remain visible rather than silently counted as successes. Wilson intervals are included only when the rows represent unique cases; repeated outputs of the same task are correlated, so the harness omits that row-level interval when repetitions are present.

Paired comparisons match case and repetition. They average repetition-level differences within each case and bootstrap whole cases with 2,000 reproducible resamples. The interval describes sampling uncertainty under this procedure; it does not cure a biased convenience corpus, public-task contamination, model drift, judge bias or cherry-picked outcomes. With fewer than two decidable cases, the bootstrap interval is omitted. A narrow interval from this small synthetic starter set still does not demonstrate universal effectiveness.

Semantic preferences receive a separate case-weighted net preference: candidate win is +1, baseline win −1, tie 0. Missing, uncertain and declared-deviation pairs are counted separately, and excluded from the effect estimate. Descriptive preference counts and rubric totals still include reviewed deviation cases, identified in the report. Check those exclusions before interpreting the interval. Weighted rubric totals do not become an overall score.

Latency and token fields are **imported measurements**, summarized with missing counts. The harness did not time model generation or independently count provider tokens. Compare provider costs only from actual pricing and actual usage, recorded separately; no pricing constants are embedded. Include protocol overhead, tool calls and correction attempts in an end-to-end efficiency analysis.

## 7. Grow the corpus without gaming it

The starter corpus has 36 generation tasks, 12 repairs, and 12 exact preservation controls across 12 domains. It contains a few multilingual tasks, not representative language coverage. Its purpose is to make important failure modes testable, not estimate their real-world frequency.

Add representative tasks with consent and appropriate rights. Keep exact requested behavior, grounded source material and realistic counterexamples. Separate tasks used to improve the prompt from an independently maintained holdout. Preregister important comparisons, output budgets, exclusion rules and criteria before reading results. Preserve previous protocol snapshots and failed cases. Add tests for an evaluator bug without relabeling an inconvenient legitimate output just to improve the headline metric.

Preservation controls should include good professional, casual, technical, creative and non-English work. Check that revisions preserve facts, voice, useful uncertainty, interface contracts and formatting. Exact-match controls intentionally ask for exact preservation; do not apply their strictness to open-ended creative tasks.

## Python use

The command implementation is importable from `scripts/slopbench.py`:

```python
from pathlib import Path
import sys
sys.path.insert(0, str(Path("scripts").resolve()))
from slopbench import prepare, evaluate_run, blind_pairs, add_judgments

prepare("slopbench/corpus.json", "experiments/run-python", "MODEL_LABEL",
        variants=["baseline", "v5"], settings={"temperature": 0},
        split="development", repeat=1)
# After obtaining real outputs externally:
# report = evaluate_run("experiments/run-python", "experiments/responses.json")
```

`prepare` writes an absent output directory. `evaluate_run` returns a report without writing it. `blind_pairs` writes a new review-packet directory. `add_judgments` returns a report augmented with separate semantic-review results. None of these functions executes an AI or arbitrary submitted code.
