# Repair without hiding regressions

Slopward separates producing a candidate edit from verifying it. The CLI does not silently rewrite the user's source, call an AI provider, or convert a clean syntax check into approval. The default prompt asks the AI to make targeted repairs; the optional toolkit can examine proposed bytes against its limited automated checks.

## A narrowly bounded deterministic repair

If a UTF-8 TXT file violates an explicit `require_final_newline: true` policy, Slopward can propose exactly one appended LF byte:

```bash
python slopward.py repair draft.txt --root path/to/project --proposal draft.proposed.txt
```

The proposal must be a new file. Slopward preserves the original, checks that the original byte prefix is unchanged, reruns the plain-text and advisory checks, and reports source/proposal hashes, before/after results, and untested semantic dimensions. It refuses empty files, existing output paths, unsupported formats, satisfied policies, and changes to bound inputs during preparation. It does not normalize line endings, reformat paragraphs, or apply the proposal.

The result is `PROPOSED_NOT_APPLIED`. Compare the recorded source hash again before replacement. After applying an accepted change, rerun the full project and create fresh release evidence; the old report binds the old bytes.

## Check a candidate produced by an AI or a person

For any declared artifact, supply a separate candidate file:

```bash
python slopward.py repair-check answer.py --root path/to/project --proposal answer.proposed.py --output comparison.json
```

The candidate uses the target artifact's original pathname and extension in an isolated temporary copy of the explicitly bound files. Slopward runs only its built-in read-only checks before and after; it does not execute project code. Both the real source and candidate remain untouched.

The comparison reports:

- Checks that previously passed and now fail or cannot run.
- Checked dimensions lost because a check became unavailable.
- Newly reported and resolved findings, including advisory hints.
- Remaining blocking findings and both artifacts' coverage scopes.
- Exact source, candidate, and input-snapshot identities.
- Required contextual review for meaning, facts, voice, behavior, and the brief.

`PROPOSAL_REGRESSION` means a previously passing required check regressed or an observed coverage dimension was lost. `PROPOSAL_REQUIRES_REVIEW` means neither of those conditions was found; the proposal may still be worse, factually wrong, incomplete, or blocked by unresolved defects. Inspect `unresolved_blockers`, `new_findings`, and the manual requirements. Neither status is an approval or an assertion of improvement.

For example, replacing `return a + b` with `return a - b` can pass the same Python syntax check. The comparison explicitly keeps behavior `NOT_TESTED`. Use project behavior tests or independent review before accepting it. Similarly, a false factual claim can pass text integrity checks; no automated semantic correction is claimed.

### Bounded staging and changes during review

Proposal comparison rejects noncanonical proposal aliases, verifies each explicitly bound path, limits the proposal to 64 MiB and the copied project inputs to 256 MiB, and enforces the limits while copying. Copied bytes must match the initial hashes. Source, dependency, or proposal changes during comparison invalidate it. These safeguards prevent a comparison from silently combining different revisions; hashes establish identity only.

Large media or production datasets need a separate, appropriately bounded review workflow. The generic staging limit is not an excuse to omit them and claim complete verification. Existing FFmpeg and parser limitations continue to apply.

## A practical acceptance checklist

1. Confirm the candidate addresses a concrete defect in the original request.
2. Compare the exact original and proposed artifacts. Preserve all facts, intended qualifications, voice, interfaces, and constraints unless the requested repair requires a change.
3. Review introduced findings and rerun appropriate independent checks. Use real behavior tests for code, source comparisons for claims, rendered previews for layout, and listening/playback for media.
4. Keep the candidate only if the relevant improvement is supported and the regression checks are adequate for the task. Strong original work may need no edit.
5. Apply the accepted candidate explicitly, then generate a fresh run and any required release attestations.

The human or AI making the candidate is not automatically an independent judge. A second critique from the same model can help find defects but does not provide external verification. Record evidence proportionately; simple edits should not require an elaborate report, while consequential changes need stronger checks.
