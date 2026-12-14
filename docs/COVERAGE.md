# What Slopward actually checks

The engine reports the scope of every automated check for every declared artifact. A successful syntax or container check never becomes a claim that the work is correct, useful, secure, or well crafted. The standalone prompt is separate: these tools run only when someone explicitly invokes the CLI or Python API.

## Read the status correctly

| Status | Meaning | Next step |
| --- | --- | --- |
| `BLOCKED` | A required automated check failed or could not run. | Fix the defect or provide the missing runtime, then rerun. |
| `NEEDS_VERIFICATION` | At least one artifact has no completed automated check. This includes unsupported formats; an empty task list is not a success. | Inspect the reported gaps and supply suitable external or manual evidence. |
| `CHECKS_COMPLETE_MANUAL_REVIEW_REQUIRED` | Applicable automated checks completed without a blocking result. | Review the brief, content, behavior, and other untested dimensions. |
| `RECORDED_RELEASE_GATES_SATISFIED` | The current files and recorded review evidence satisfy the configured release procedure; built-in checks were rerun. | Interpret the separate `automated_status` and remaining coverage gaps. This status authenticates neither the reviewer nor the truth of the review. |

`run` returns exit 1 for `BLOCKED` and `NEEDS_VERIFICATION`, exit 2 for invalid input or a command error, and exit 0 for completed checks requiring manual review. An exit 0 is not final approval. `plan` describes planned scope without running checks.

## Per-artifact coverage

A run report contains `coverage`, a `coverage_digest`, and a flattened `verification_gaps` array. Each artifact has:

- A `coverage_status`: `NO_AUTOMATED_CHECK`, `CHECKS_UNAVAILABLE`, or `LIMITED_CHECKS_RUN`. Plans use `PLANNED` where a check exists.
- The check IDs, precise scopes, observed statuses, and advisory/blocking classification.
- `checked_dimensions`, which names only dimensions for which a check actually completed. A completed check can fail; “checked” does not mean “passed.”
- Explicit `NOT_TESTED` dimensions, such as behavioral correctness, factual support, meaning and voice, visual quality, or compliance with the brief.

The report deliberately has no overall quality percentage. A checked dimension is a narrow observation, not coverage of every possible failure in that category. Coverage metadata and profile definitions are bound to the run and verified again during release review. Editing the gap list invalidates the report.

## Built-in checks and their limits

| Artifact | Automated checks | Still requires evidence or review |
| --- | --- | --- |
| `.txt`, `.md`, `.rst` | UTF-8 and non-whitespace text; narrow advisory placeholder/chat-leak hints. An explicit final-newline policy applies only to TXT. | Facts, source support, reasoning, meaning, audience fit, voice, and task completion. |
| `.py` | Python parse/compile acceptance without execution. | Behavior, error paths, dependency compatibility, security, and performance. |
| `.js`, `.mjs`, `.cjs` | Optional installed Node.js syntax check without execution. | Behavior, dependencies, actual package mode, integration, security, and target-runtime compatibility. |
| `.json` | JSON syntax, duplicate object keys, non-finite literals and overflowing numeric exponents. | Application schema, truthful data, meaning, and downstream behavior. |
| Encoded video | Optional FFprobe metadata and FFmpeg final decoding, plus declared requirements. | Actual composition, continuity, factual content, legibility, audio quality, and creative merit. |
| `.png` | PNG container signature, chunks, checksums, and required structure. | Rendered pixels, semantic content, visual quality, or accessibility. |
| `.wav` | PCM metadata and sample payload integrity. | Listening review, intelligibility, clipping assessment, pacing, and sound quality. |
| `.docx`, `.pptx`, `.xlsx` | Required OOXML archive parts and ZIP CRC. | Rendering, formulas, factual accuracy, layout, reading order, and usability. |
| Explicit media manifest | Manifest contract, bound references, and timeline structure. | Truth of claims, actual scene contents, approval truth, and perceptual quality. |
| Other formats, including TypeScript/JSX/Rust/Java/SVG | Hash binding only; no built-in check. | A suitable external tool or manual review of the real artifact. |

Dependencies are hash-bound inputs, not automatically tested deliverables. List a file in `artifacts` if it needs its own check. Bind every dependency that affects the interpretation of a result; imports and scene graphs are not discovered automatically.

### JavaScript without execution

The JavaScript adapter feeds source bytes to Node's documented `--check` mode through standard input in a temporary empty directory. Inherited `NODE_*` variables are removed so `NODE_OPTIONS` cannot preload a module during parsing. No project imports, hooks, loaders, or code are executed. `.mjs` uses module grammar; `.cjs` uses CommonJS grammar. `.js` is accepted if either grammar parses, because the checker does not resolve project package configuration. Its report therefore keeps module compatibility untested.

Node.js is optional. Missing Node, an unsupported runtime, a timeout, a parser-process problem, or the 8 MiB source bound yields `NOT_TESTED`, which blocks this required check. The actual Node runtime path, version, and binary hash participate in cache/release identity. First-party parsers still require a trusted local runtime and appropriate inputs; they are not a sandbox for hostile binaries or parser exploits. See the [Node.js command-line documentation](https://nodejs.org/api/cli.html#-c---check) for the underlying syntax-only behavior.

## Compose review profiles

The project contract accepts exactly one of `profile` or `profiles`. Existing single-profile projects remain valid:

```json
{
  "schema": 1,
  "profile": "writing",
  "artifacts": ["draft.txt"]
}
```

For work spanning domains:

```json
{
  "schema": 1,
  "profiles": ["writing", "research"],
  "artifacts": ["report.md"],
  "dependencies": ["source-notes.txt"],
  "instructions": ["Preserve the author's qualifications and intended audience."]
}
```

Exact normalized shared requirements merge once; domain-specific requirements keep names such as `writing:voice` and `research:sources`. Shared requirements use IDs such as `shared:brief`, with all contributing source gates retained. A merged gate is waivable only if every contributing gate allows it. Similar wording is not treated as semantic equivalence. Single-profile gate IDs remain unchanged.

Every selected profile's content hash participates in cache and release binding. Optional context rules can match any selected profile. Structured conflicts are still reported rather than silently resolved. The compiler counts characters, not tokens; if mandatory requirements exceed the budget, it fails instead of dropping them.

A single project may compose a media profile with writing or research, but cannot use both `asset-media` and `evidence-media` against one manifest. Use separate project contracts for two different manifest types.

## Unsupported artifacts in release review

An artifact without a built-in check gets an additional nonwaivable `coverage:<id>` review gate. The gate names that exact artifact and requires appropriate external or manual evidence. `release init` can create this review from a `NEEDS_VERIFICATION` report; it does not erase the gap. `release check` can confirm recorded evidence only after all gates are satisfied, and still reports `automated_status: NEEDS_VERIFICATION` with the unchanged untested dimensions.

Release manifests now use schema 3 with a schema 2 inner review. Regenerate earlier run and release files; a historical report cannot establish a new engine's release status. Recorded names and hashes are not signed identity or proof of truth. Material evidence must come from actual work.

## Route tools only on comparable evidence

The router first checks current qualification and evidence hashes. It compares metrics only when reports share an explicit `corpus_sha256`, `split`, and `protocol_sha256`. If supplied, an `evaluation_context_sha256` also separates cohorts. Different or missing identities produce `NEEDS_COMPARABLE_EVIDENCE`, with no selected ranking and an alphabetical unranked list.

Evaluate candidates on one shared protocol, or explicitly choose one returned cohort:

```bash
python slopward.py route code --db .slopward/qualification.sqlite3
python slopward.py route code --db .slopward/qualification.sqlite3 --cohort EXACT_RETURNED_SHA256
```

A sole eligible legacy candidate can be shortlisted within budgets as `SINGLE_CANDIDATE_NOT_RANKED`; this is not an efficacy comparison. Even within a matching cohort, metric ordering is not a significance test or proof that the corpus represents your project. Source reviews, execution provenance, license suitability, and measured costs still require substantive evidence. No routing action installs or executes a tool.
