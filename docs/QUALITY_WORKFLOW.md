# A defect-first production workflow

The purpose of anti-slop tools is to improve work, not to make AI authorship undetectable. Never equate a stylistic signal, AI probability or popular opinion with proof of bad quality. Prefer project-specific evidence and independent tests.

## 1. Select an appropriate stack

Use `python slopward.py shortlist PROFILE` (profiles: universal, writing, code, web-ui, research, documents-slides, image, animation, audio, agent-workflow, asset-media, evidence-media). It prints a small set of documentation-based starting points and the corresponding gates. Do not install hundreds of overlapping skills. First inspect a candidate with `python slopward.py inspect OWNER/REPO --tree`. Read the pinned source, license, install scripts, hooks, dependencies, permissions, and unresolved issues. Record a deliberate adoption decision with the [review template](../examples/upstream-review.json). Only use tools whose role and permission requirements fit the actual project; do not grant them credentials or execute unreviewed instructions. A style rule should not silently override approved creative direction, facts, or existing conventions.

## 2. Measure effect before adopting

Make a representative set of existing defects and good counterexamples. Each case has an ID and a list of defect identifiers; clean cases have an empty list. Fix the labels before comparing tools. Record each tool's predictions with exactly the same IDs and defect taxonomy; missing cases cannot be called passes. Run:

```bash
python slopward.py evaluate cases.json baseline-predictions.json
python slopward.py evaluate cases.json new-tool-predictions.json --min-recall 0.85 --max-clean-false-alarm 0.10
```

Thresholds are examples, not universal. Also track reviewer time, runtime, false-positive repair effort, changed facts, and context/token cost. Keep a held-out corpus so you do not tune to the same examples you score. Do not compare tools that detect different defect categories as if they were interchangeable. A meaningful adoption requires better outcomes on the same project and no unacceptable regressions. If a rule adds noise or conflicts with intentional style, remove or scope it. Use an independent reviewer for nonmechanical decisions.

The included six-case text diagnostic demonstration has four true positives, one false positive and no missed labeled defects (80% precision, 100% recall, 33% false-alarm rate on three clean cases). Its legitimate mention of TODO is intentionally flagged: review hints need human judgment. These six synthetic cases are not a general accuracy benchmark. The command `python slopward.py evaluate examples/evaluation/cases.json --scan-text` reproduces the demo.

## 3. Establish release criteria before production

From the project directory (replace `PATH_TO_REGISTRY` with the absolute path to this repo):

```bash
python PATH_TO_REGISTRY/slopward.py quality init asset-media final.mp4
python PATH_TO_REGISTRY/slopward.py quality probe-video final.mp4 --width 1920 --height 1080 --require-audio
```

Choose the correct profile and every final deliverable. `init` records SHA-256 hashes and the exact profile revision. Use `--root` if your project is elsewhere. Use `--manifest` to keep separate versions and prevent overwriting previous reviews. The manifest is a local review record, not a signed certification.

For each gate, create a real, nonempty evidence file (test log, annotated shot review, citation map, screenshot, etc.) within the project root. Inspect the actual artifact before entering a status. The reviewer name is an attestation supplied by the reviewer, not verified identity. Example:

```bash
python PATH_TO_REGISTRY/slopward.py quality record camera PASS --reviewer "Reviewer" --reason "Checked shot continuity against the approved animatic" --evidence evidence/camera-review.txt
python PATH_TO_REGISTRY/slopward.py quality check
```

A gate is `NOT_TESTED` until verified; use `FAIL` when a defect remains. `NA` is allowed only for profile-specific optional gates with a reason (for example, no sound in a deliberately silent film). Never fabricate logs or use a plan as proof of final output. Changes to reviewed deliverables, profile definitions or evidence require a fresh review. `check` blocks missing gates, unresolved defects, invalid waivers, missing evidence, altered requirements and stale hashes. `RECORDED_GATES_SATISFIED` only establishes manifest consistency; it cannot verify reviewer honesty or aesthetic merit.

The optional ffprobe diagnostic checks encoded dimensions, video and audio stream presence and positive duration; it does not decode every frame, test sound synchronization, inspect subtitles, or judge continuity. Use FFmpeg playback, actual frame review and audio review for those checks. Text scan hints are not hard gates; quoted text, legitimate code examples and domain-specific terms can produce false positives.

## 4. Domain-specific review

Apply the relevant lenses in [SLOPWARD.txt](../SLOPWARD.txt). For creative work, inspect real previews and verify the intended style, readability, continuity and technical specifications. For evidence-led media, verify source support and the correspondence between claims and visuals. For code, test actual behavior. For writing, preserve meaning and audience fit. Do not impose one output format or style across tasks.


## 5. Integration pattern

Keep the master prompt in your project's local agent instructions as an adoption directive, not a competing global personality. Use selective routing: load only one primary guide for each domain, one independently useful checker and your actual project constraints. Record chosen tools, pinned revisions and rationale. Run cheap deterministic checks during work; expensive visual/playback and human review only for affected artifacts and final export. Reuse evidence only when artifact and profile hashes are unchanged. Separate baseline defects from new defects. Recheck every repaired gate and preserve the previous evidence trail.
