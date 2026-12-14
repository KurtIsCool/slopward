# Move from v4 to v5

## If you use the prompt

Replace the older prompt with the complete v5 standalone file in a fresh conversation. Add your task, source material and important constraints. Existing conversations may retain earlier instructions, so a new conversation is the cleanest way to compare versions. The protocol does not install itself globally or create persistent memory.

`SLOPWARD.txt` remains the same entrypoint and `python slopward.py prompt` still prints it exactly. `SLOPWARD.md` is an identical alternate file. Do not load both copies together. `python slop.py` remains a compatibility alias.

## If you use project checks

Existing schema 1 configurations with a single `profile` remain accepted. To combine domains, replace that field with `profiles`, for example `["writing", "research"]`. Do not supply both. Configured artifact and dependency paths remain explicit and relative to the project root.

Changes requiring attention:

- A zero-check or wholly unavailable artifact now yields `NEEDS_VERIFICATION` rather than a misleading completed-check status. The CLI exits 1 for that result.
- Markdown and RST now receive UTF-8/nonempty checks as well as advisory text hints. Whitespace-only text fails integrity checks.
- JavaScript files use optional local Node syntax checks. Missing Node is `NOT_TESTED`, not PASS. TypeScript/JSX remains unsupported by automated parsing.
- Nonfinite JSON exponent overflow is rejected in addition to NaN/Infinity and duplicate keys.
- Composite profiles retain every selected profile hash and domain-specific gate. Exact shared requirements are merged once; similar wording is not assumed equivalent.
- Every report records narrow automated scopes and unverified dimensions. Do not interpret those as a quality percentage.

Regenerate run reports and release reviews under v5. The engine fingerprint changes, so old cache entries are not evidence for the new version. Release manifests now use schema 3 with an inner schema 2 review. Do not edit old files to make them look current; run checks and gather real reviewer evidence for the actual new snapshot.

## If you compare or route external tools

New imported comparison reports include explicit corpus, split and evaluator protocol identity. The router refuses to rank tools with different or missing comparable evidence. It returns unranked cohorts and can accept an explicitly selected cohort. Legacy qualification records remain records of their earlier evidence; they do not become comparable merely by changing version strings.

No upstream has been automatically approved, downloaded or installed. The catalog snapshot remains dated December 12, 2026. V5 adds knowledge structure and experiment tooling, not a claim to have reaudited every catalog entry.

## If you propose repairs

`repair` still proposes only the narrow configured text-newline correction. Use `repair-check` to compare an existing proposal against the original with built-in checks. Neither command applies the edit or proves semantic preservation. Review the diff, check the task-specific behavior and then deliberately apply an accepted proposal using your normal workflow.

## If you maintain the repository

The short README is generated from `docs/README.template.md`. The full readable index now lives in `docs/CATALOG.md`; the searchable catalog remains `docs/index.html`. Regenerate with `scripts/catalog.py`, `scripts/browser_catalog.py` and `scripts/start_page.py`. The last command embeds the exact current prompt and module contents into the offline copy page.

Keep model responses and private evidence in ignored local run folders. Only publish datasets and outputs whose sharing is authorized. The bundled public task corpus, instructional examples and software tests have distinct purposes and must not be relabeled as independent production efficacy evidence.
