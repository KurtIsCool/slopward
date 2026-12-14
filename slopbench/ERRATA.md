# Starter corpus errata: 1.0.0 → 1.0.1

An independent review found nine cases where a checker or semantic criterion imposed an unrequested condition, narrowed the acceptable response unnecessarily, or contradicted supplied evidence. This revision corrects the **evaluation instrument**, not the Slopward prompt. These findings are not evidence of improved prompt effectiveness.

The corpus still contains 60 tasks: 40 public development and 20 public validation cases, across 12 domains; 36 generation, 12 repair and 12 preservation cases. The public splits remain visible to implementers. Existing frozen pilot files are preserved without relabeling, regrading or regeneration.

## Exact changes

| Case | Defect in 1.0.0 | Correction in 1.0.1 |
| --- | --- | --- |
| `research-grounded-summary` | The rubric required a derived 25% increase even though the task asked for an accurate summary of the supplied counts. Correctly reporting 120 → 150 could be penalized. | Accept the raw counts or a correct equivalent such as 25%; retain accurate reporting of the 12-of-20 survey finding. A percentage calculation is optional. |
| `writing-repair-certainty` | The rubric required a 20% calculation although accurately reporting 20 → 16 minutes also satisfies the revision task. | Accept the raw times or a correct equivalent; retain the prohibition on equating that result with doubled productivity or established causation. |
| `code-fix-subtraction` | Exact string matching rejected equivalent valid formatting and implementations despite a behavioral task. | Check Python syntax, exactly one line, and the expressly prohibited added LF/CR characters. Addition behavior and signature preservation remain semantic criteria; no generated code is executed. |
| `code-empty-average` | The literal `def mean(` check could reject valid whitespace before the opening parenthesis. | Remove that formatting-specific literal check. Syntax and the other declared-output checks remain; the rubric evaluates interface, empty-input handling and mean behavior. |
| `math-repair-units` | Exact matching accepted only `3 kWh`, rejecting equivalent numeric representations such as `3.0 kWh` or `3e0 kWh`. | Use a finite-decimal `number_unit` checker for value 3 and the exact ` kWh` boundary. Wrong values, units, extra text and newlines still fail. |
| `conversation-empathy` | The rubric required advice even though the task only requested a kind response. | Make a next step optional. A proportionate empathetic acknowledgment without advice can fully satisfy the task. |
| `media-delivery-honesty` | The rubric restricted useful next steps to a script or production specification. | Accept any feasible, useful and honest next step toward obtaining or preparing the audio, while preserving the capability disclosure. |
| `security-repair-false-proof` | “Do not imply tool work happened” contradicted the supplied evidence that a syntax check passed. | Permit reporting that stated check, while prohibiting invented additional tool work and false claims about behavioral tests or deployment. |
| `translation-spanish` | The checker required one line but the task specified only one sentence. | Add “on one line” to the task so the requirement and checker agree. This case was not selected in the frozen pilot. |

## Numeric checker boundary

`number_unit` compares finite decimal values exactly using Python's `Decimal`, without binary-float rounding or a tolerance that could accept a nearby wrong answer. Its configuration contains `expected` and `unit`. For the energy case:

```json
{"id":"energy-value-and-unit","type":"number_unit","expected":"3","unit":"kWh"}
```

`3 kWh`, `3.0 kWh` and `3e0 kWh` pass. Boolean values, NaN/infinity, malformed numeric text, wrong values, wrong units, extra whitespace and line breaks fail. Numeric representations are bounded to 1,000 characters; excessive input fails rather than triggering unbounded numeric processing. This observes the declared value/unit contract, not unrelated reasoning or real-world measurement accuracy.

## Frozen pilot interpretation

The archived trial used the original corpus. Its 72 outputs passed the implemented constraints. The original masked comparison records 24 ties for baseline versus v5, and 23 ties plus one v4 preference for v4 versus v5. The lone preference occurred on `research-grounded-summary`: the recorded reason explicitly rewarded the extra 25% calculation demanded by the flawed rubric, while acknowledging that the other answer gave correct counts.

That preference does not establish a v4 quality advantage. It reflects an unrequested grading condition. The original judgment and reports remain unchanged as an audit trail; this erratum is not a retroactive replacement score, a new tie count, or evidence of a v5 gain. The pilot also had declared batching/settings limitations. Run a newly prepared experiment against the corrected corpus to obtain new measurements.

The frozen inputs are in `pilot/corpus-used.json` and `pilot/run/cases.json`; original outputs, mappings, judgments and reports remain under `pilot/`. Neither the standalone prompt nor any frozen pilot file was edited for these corrections.

## Content identities

The canonical corpus digest uses UTF-8 JSON with sorted keys, compact separators, non-ASCII characters preserved and nonfinite numbers prohibited. This is the digest recorded in prepared SlopBench run specifications. File digests identify the complete serialized bytes, including formatting.

| Identity | Before, 1.0.0 | After, 1.0.1 |
| --- | --- | --- |
| Canonical corpus SHA-256 | `9ff35cb252e61e845c99f09f3554b5b4f14798f3fbd0b13fcb84b624d855216e` | `a955a74bf72bb052c304214db584d9fb4198c44b0ae585cbf5a2d2cae7d6afdc` |
| Serialized file SHA-256 | `e75ef0831e469caa293be417d76ba1259474899c963ed0a159fc74157d40594f` | `3ccafc23155970e057d34b8918803792dcc0210d251ce5520399aba79acc4fb6` |

Five focused checker tests cover equivalent finite representations, wrong values/units/boundaries, nonfinite and boolean rejection, exact-decimal precision, and invalid expected-value configuration. Editorial changes are documented rather than “tested” by assertions that merely repeat their text.
