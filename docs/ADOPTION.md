# Adopt selectively, not by bulk-installing

A directory of tools is not a coherent production system. For each project choose the minimum relevant tooling, verify the actual upstream instructions at a pinned revision, compare licenses, inspect executable hooks and network permissions, and run a baseline and a failure fixture. Keep an audit record. Never install all discovered repos or blindly follow remote instructions.

| Domain | Gate | Evidence required |
| --- | --- | --- |
| Writing | Specific claims, appropriate voice, no invented details | Original sources and before/after comparison; respect disclosure requirements |
| Code | Working behavior, maintainability, least complexity | Tests, lint, type checks, targeted diffs, no placeholder implementations |
| UI | Distinct direction, accessible and working interaction | Real screenshots at multiple sizes, keyboard and state checks |
| Slides/docs | Clear information hierarchy, real data, readable composition | Rendered pages, source verification, overflow and layout inspection |
| Images | Subject integrity, purposeful composition and rights | Inspect full-resolution outputs and reference/asset provenance |
| Animation/video | Staging, continuity, timing, camera, sound and storytelling | Shot-by-shot review, actual frames, playback and audio sync; no fake pass claim |
| Research | Claims supported and uncertainty explicit | Primary citations, inspect evidence and avoid fabricating data |
| Media detection | Calibrated uncertainty, context and consent | Multiple signals, appropriate benchmarks; never equate AI likelihood to low quality |

## For general users

Start with [SLOPWARD.txt](../SLOPWARD.txt). Adapt the review depth to the task. For professional workflows, choose the applicable profile and validate any new tool against representative positive and negative examples. Preserve the existing project's requirements and creative style. Do not install third-party tools simply because they appear in the index.


## Agent instructions to paste into a project

> Read the relevant categories of Slopward. Choose a small set of upstream tools based on this project's actual problems. Verify the canonical URLs, current licenses, permissions, source and exact revisions before proposing installation. Do not install all tools, run unknown code, or import conflicting rules. Establish project-specific quality gates and evidence fixtures before changes. Review the actual deliverables after generation. Report PASS, FAIL or NOT TESTED per gate with evidence and preserve known limitations. Fix verified defects without changing intentional style or fabricating evidence. Do not claim authorship detection establishes whether a person used AI.
