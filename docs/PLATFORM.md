# Slopward 5.0 — optional quality engineering toolkit

Slopward remains an offline-first, dependency-free Python registry. The local engine provides scoped automated checks, explicit coverage gaps, composite profiles and bound review evidence. See [coverage](COVERAGE.md), [repair comparison](REPAIRS.md), [SlopBench](SLOPBENCH.md), [integrations](INTEGRATIONS.md), and [v5 migration](MIGRATION-5.md). It uses your existing project conventions, not a universal aesthetic or authorship score. Python 3.10+; FFmpeg/FFprobe optional for encoded video. Docker is optional and only invoked explicitly. Run the examples from the Slopward directory; use `python /path/to/slopward/slopward.py` if the tool lives elsewhere.

## Quick start

```powershell
python slopward.py plan --root examples/benchmarks/asset-clean
python slopward.py run --root examples/benchmarks/asset-clean --output asset-run.json
python slopward.py run --root examples/benchmarks/evidence-clean --output evidence-run.json
python slopward.py dashboard evidence-run.json --html evidence-report.html
python slopward.py compile --root examples/benchmarks/evidence-clean --budget 5000
python slopward.py lab --split validation
python -m unittest discover -s tests -v
```

The example media manifests are **synthetic**. Do not mistake mock asset bytes for production assets or the mock source excerpt for scientific evidence. The `asset-bad-asset` and `evidence-zoom` directories demonstrate blocking failures (exit 1). `run` returns 0 only if required automated checks pass and every artifact has at least one completed check; this is not final creative approval. `BLOCKED` and `NEEDS_VERIFICATION` return exit 1. Exit 2 indicates invalid configuration/input or command error. Inspect reports rather than interpreting exit 0 as release sign-off.

## Project contract

Write `slopward.project.json` in your target project, using explicit relative POSIX-style paths (`assets/model.blend`, not `assets\\model.blend`). Example for writing:

```json
{
  "schema": 1,
  "profile": "writing",
  "phase": "final",
  "artifacts": ["draft.txt"],
  "dependencies": ["editorial-guide.md"],
  "instructions": ["Preserve the author's intended voice and meaning."],
  "constraints": {"tone": "plain"},
  "optional_rules": [
    {"id": "tone-decorative", "key": "tone", "value": "ornate", "text": "Use ornamental prose.", "profiles": ["writing"]}
  ],
  "require_final_newline": true
}
```

Required: `schema`, `artifacts`, and exactly one of `profile` or `profiles` (a nonempty list). `phase` defaults to `final`; `preflight` and `preview` are not final sign-off. `dependencies` are explicitly tracked for cache invalidation and release binding, not automatically inferred. Bind every external input that matters. `instructions` preserve project choices; `constraints` take precedence over optional rules with the same key. Optional conflicting values are omitted and reported. Required profile gates cannot be dropped to fit a budget. The compiler measures characters, not model tokens; free-text semantic conflicts are not solved automatically.

Supported profiles are the 12 existing profiles in `profiles/`. The planner selects first-party checks by file type and phase:

| Check | Scope | Blocking? |
| --- | --- | --- |
| `text-hints` | Contextual review hints in Markdown, TXT, RST | No |
| `plain-text` | UTF-8, non-whitespace text for TXT/MD/RST; opt-in final newline for TXT | Yes |
| `python-syntax` | Compile only; never execute project Python | Yes |
| `javascript-syntax` | Optional Node syntax-only check for JS/MJS/CJS; project code is never executed | Yes |
| `json-syntax` | Syntax, duplicate object keys, non-finite literals | Yes |
| `media-preflight` | Bound manifest, catalog/claim structure, shot timeline | Yes |
| `media-metadata` | Encoded video, dimensions/audio if required, declared FPS/duration/dimensions | Yes |
| `media-decode` | Full A/V decoding in final phase, not an audiovisual human review | Yes |
| `png-structure` | Chunk integrity, checksums and required chunks | Yes |
| `wav-structure` | PCM header and sample payload integrity | Yes |
| `office-container` | Required OOXML package parts and ZIP CRC, not document rendering | Yes |

Unknown artifact formats are still bound by hashes, explicitly report `NEEDS_VERIFICATION`, and require a nonwaivable artifact-specific review gate. Every report includes narrow check scopes and `NOT_TESTED` dimensions. The syntax checker is not a software behavior test; PNG CRC does not prove visual quality; archive checks do not validate a document's layout. Media checks need local FFmpeg binaries. Missing tools and checker exceptions are `NOT_TESTED`, not PASS. Use trusted local input files; first-party parser checks are not a security sandbox for hostile media or archives.

## Efficient checks and evidence

```powershell
python slopward.py run --root C:/your/project --jobs 4 --output run.json --journal history.sqlite3
python slopward.py run --root C:/your/project --jobs 4 --output next-run.json --journal history.sqlite3
python slopward.py history history.sqlite3
python slopward.py dashboard next-run.json --html review.html
```

By default the cache is `.slopward/cache.sqlite3` under the project root. Keys include the individual check inputs, declared dependencies, engine/profile fingerprints, options and execution environment (including media binaries when used). The runner uses bounded threads and SQLite; it does not save results if inputs change during execution. `--refresh` bypasses stored results; `--no-cache` disables persistence. Dependencies are deliberately explicit, not inferred from code imports or scene graphs. Local journals are opt-in, store finding identities and counters, and do not send telemetry. Compare equal project scope; a removed file can appear as a resolved finding. `data/platform-cache-benchmark.json` documents the measured synthetic workload, not actual render performance.

## Optional media preflight and final export

The `asset-media` profile checks declared approved asset bytes, catalog revision, shot timeline and asset references. Use the synthetic example `examples/benchmarks/asset-clean/scene.json` as a schema reference. The `evidence-media` profile checks claim/source locators, shot references and optional evidence-reveal specifications. Use `examples/benchmarks/evidence-clean/scene.json` as a reference. These are optional structured media workflows, not prerequisites for using the universal prompt. No particular aesthetic, audience, aspect ratio or production software is assumed.

At preflight, set `phase: "preflight"` and list the media manifest as an artifact. At final, set `phase: "final"`, list the actual video as an artifact and bind the manifest and inputs as dependencies using `media_manifest`. The evidence manifest requires positive canvas dimensions and may explicitly declare `expected_aspect: [16, 9]` (or any other positive integer ratio). Without that field there is no required aspect ratio. Set `video` options only to match the actual brief. The checker compares encoded dimensions where declared, FPS and timeline duration; FFmpeg is required for final decoding. The checks validate structure and integrity, not creative merit, factual truth, or actual scene contents. Review the real output separately.

Migration from prior versions: select the corresponding general media profile, replace the older manifest configuration key with `media_manifest`, update the manifest's profile field, and regenerate reports and review evidence. Old reports do not establish current release status.

## Evidence-bound release

Prefer the new `release` commands over the legacy `quality` gate for configured projects. Use one specific final report and separate review evidence for each gate:

```powershell
python slopward.py run --root C:/your/project --output run.json
python slopward.py release init --root C:/your/project --report run.json --review release.json
python slopward.py release record --root C:/your/project --report run.json --review release.json --gate brief --status PASS --reviewer "actual reviewer" --reason "Actual acceptance criteria reviewed" --evidence review/brief.md
python slopward.py release check --root C:/your/project --report run.json --review release.json
```

Record each applicable gate individually; do not copy the illustrative PASS without doing the review. The report is bound to the project configuration, exact file list and hashes, profile, engine, and runtime. Final check reruns required automated checks without cache and rejects changed evidence, missing gates, altered artifacts and stale results. This intentionally costs more than cached preflight. Human attestations are unsigned and not independent authentication; never treat a hash as proof of truth. The `quality` legacy commands remain for backwards compatibility. No final deliverable approval is granted here.

## Upstream qualification and routing

```powershell
python slopward.py qualify seed
python slopward.py qualify list
python slopward.py route asset-media
python slopward.py qualify history --id 724118604
python slopward.py inspect OWNER/REPO --tree
python slopward.py expand OWNER/REPO --depth 2 --max-repos 20 --max-requests 100
```

`qualify seed` imports six real public repositories' commit-pinned README observations. They are **inspected**, not evaluated or approved. Use `qualify add --review review.json --evidence-root /path/to/evidence` to append a documented transition. States: candidate → inspected → evaluated → approved/rejected → retired. New revisions need fresh inspection. Stable GitHub ID tracks renamed repositories. The reviewed evidence can identify forks but does not automatically prove lineage. A qualified record requires actual source, license, permission, dependency, benchmark and corpus reviews. Approval requires a verified local report bound to the commit, ≥20 labeled positive and ≥20 clean cases, ≥95% recall, ≤5% clean false alarms, and measured improvement over baseline. Those are policy minima, not guarantees or confidence intervals. Use representative independent cases, including meaning/craft regressions.

`compare cases.json baseline-predictions.json candidate-predictions.json --repo OWNER/REPO --commit SHA --output benchmark.json` computes metrics for actual supplied predictions. Each array entry has an `id` and a list of `defects`; exact matching IDs are mandatory. The imported predictions are an attestation of work done elsewhere, not proof the tool ran. Record hashes and evidence in `examples/qualification-template.json`. The router selects only approved, current evidence, respecting domain, declared role overlap/conflicts, context and runtime budgets. It returns an advisory list only and never installs tools. Different or missing corpus/split/protocol identities produce `NEEDS_COMPARABLE_EVIDENCE` with an unranked list; metrics are only ordered within one explicit shared cohort. Choose one with `route --cohort` or evaluate candidates on a common protocol. `expand` follows commit-pinned README GitHub links with bounded depth, request budget, resumable queue and provenance; incomplete or inaccessible pages remain gaps.

## Isolated third-party adapter experiment

The optional `sandbox` command takes a local manifest such as `examples/sandbox-template.json`. It requires `--execute`, a locally available pinned Docker image, read-only explicit copied inputs, no network, a non-root user, resource limits, and a bounded JSON output contract. It does **not** pull images, execute discovered instructions, access user credentials, mount the original project, or fall back to host execution. The image and its host Docker environment must still be independently security-reviewed. Docker is not a full VM boundary; do not expose sensitive files. Docker was unavailable in the build environment; command flags, output caps, opt-in and refusal behavior are tested, but malicious-container isolation and image execution are not live-tested. Use an isolated VM for untrusted or adversarial code and validate the boundary before enabling any real adapters. The external command is not connected to automatic release gates.

## Narrow repair proposals

```powershell
python slopward.py repair draft.txt --root C:/your/project --proposal draft.proposed.txt
```

Only one intentionally limited deterministic repair is enabled: append exactly one LF to a UTF-8 `.txt` file when the explicit newline policy requires it. It writes a new file, preserves every original byte, rechecks local diagnostics and never overwrites or approves the original. Inspect the proposal, apply it yourself, rerun the full relevant checks. Creative, source-code and semantic repairs remain manual/agent-assisted. `repair-check` stages an externally supplied proposal and reports automated regressions without applying changes; see [repair comparison](REPAIRS.md).

## Reproducibility and limitations

- `python slopward.py lab` uses 32 synthetic labeled cases, a development and bundled validation split, exact case coverage, per-defect metrics and negative controls. The baseline is the v2 **text hint scanner only**, not every v2 capability. Both scanners still flag legitimate TODO/TBD wording; keep this advisory. The validation split is visible to implementers, not independent held-out production data.
- `python scripts/platform_benchmark.py` measures cache reuse on synthetic text files and a generated video. Real GPU render speed and model token consumption have not been measured.
- No third-party repository was installed or executed. No candidate was approved. Direct REST crawling and the scheduled GitHub Actions are not live-tested here. Existing catalog and discovery data are retained; there is no claim to have found all public repositories.
- Native exporters for production applications, visual critics, authenticated release signing, autonomous semantic repair and end-to-end external adapter tests remain open. The read-only SDK/API/MCP integrations are implemented and locally exercised; real third-party application compatibility must still be checked in those applications. See `ROADMAP.md` for precise workstream statuses.
