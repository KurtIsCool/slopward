# From discovery to usable knowledge

The product improves when a rule helps actual work and survives counterexamples. Adding repository names alone does not establish this. The retained catalog remains a research index; it is not loaded wholesale into the standalone protocol.

## What is in this release

`principles.json` contains original experimental principle cards. Each records a trigger, relevant domains, instruction, exceptions, negative control, verification method, provenance, lifecycle state and an explicit conflict key/value. All shipped cards are **proposed**. Research citations motivate experiments; they do not approve Slopward's wording. The standalone protocol is an original editorial design whose effectiveness must be tested.

`upstream-review-queue.json` retains the six v4 pinned README observations with explicit `extraction_status: NOT_PERFORMED`. No full source review or new licensing approval was performed for them in v5. `taxonomy.json` and `craft-patterns.json` describe defects and positive craft patterns; they are context-dependent guidance, not a classifier.

```bash
python slopward.py knowledge validate
python slopward.py knowledge list
python slopward.py knowledge select --domain research
python slopward.py knowledge select --domain research --include-proposed --budget 3000
```

The default selector accepts only approved records, so the shipped registry selects no external or experimental principles by default. `--include-proposed` explicitly permits experimental text for an evaluation. Selection is deterministic and advisory. It removes exact duplicates, omits both sides of an explicit conflicting key/value among eligible rules (retired or out-of-scope records do not suppress active rules), respects the character budget and reports omissions. It does not detect all semantic conflicts, execute text, install code or override user instructions.

## Contribution lifecycle

1. **Discover.** Record the canonical source, revision, observed scope and access date.
2. **Inspect.** Read the actual source relevant to the rule; inspect license, permissions and dependencies before adopting code or text. Keep unresolved questions explicit.
3. **Extract.** Write an original, narrow principle. Describe when it applies, when it does not, a concrete defect and a legitimate negative control. Preserve attribution. Do not copy an upstream prompt wholesale.
4. **Review.** Resolve conflicts with the task, existing instructions and other cards. Avoid arbitrary lexical bans. Review the rule's failure modes.
5. **Evaluate.** Use baseline, current protocol and candidate; compare the same tasks/settings. Include clean originals, multilingual work and meaningful adversarial cases. Separate factual correctness, preference, instruction adherence, preservation and cost.
6. **Decide.** Record evidence and the scope of the decision. An improvement for one model/domain need not generalize. Retire a rule when credible regressions outweigh its benefit.

The local validator accepts states `proposed`, `reviewed`, `evaluated`, `approved`, `rejected`, `retired`. Editing a state is not automatic approval. Both the evaluation record and its report must bind the canonical SHA-256 of the entire current principle except its state/evaluation fields; changing its instruction, scope, exceptions or provenance invalidates approval. The helper `knowledge.principle_hash(card)` computes this binding. Evaluated and approved cards must bind a separate evaluation report and independent/license/preservation reviews by exact local SHA-256. An approved card additionally requires all review statuses PASS and a measured report whose decision is PROMOTE. The report envelope is deliberately a review decision, not a fabricated universal threshold:

```json
{
  "status": "MEASURED",
  "decision": "PROMOTE",
  "corpus_sha256": "<actual corpus hash>",
  "protocol_sha256": "<actual evaluated protocol hash>",
  "principle_sha256": "<canonical current principle payload hash>",
  "split": "<actual split>",
  "scope": "<models, domains, settings and limits>",
  "measurements": "<paths and explanation of actual evaluation outputs>"
}
```

This illustration is a schema guide, not a passing report. A review must actually justify the decision; the tool checks bindings and declared statuses, not the truth of a reviewer assertion. SHA-256 protects against accidental stale evidence, not dishonest authors or signed identity. Keep a new rule proposed when evidence is missing. The validator does not enforce append-only history; use version control and independent review for governance.

Run a selected registry with `--registry path/to/principles.json --evidence-root path/to/evidence`. Evidence paths must be relative, canonical and inside their declared root. Public packages must not contain credentials or private review material. Keep locally supplied corpora and responses in ignored run directories until authorized to share.
