# Slopward 5.0.1 — publication package

**Date: December 14, 2026**

This release prepares Slopward for a public GitHub repository and adds three reusable comparison graphics. The everyday product is still one file: give an AI `SLOPWARD.txt`, then supply a task or draft.

## What is included

| Area | Delivered change |
| --- | --- |
| README | Prompt-first instructions, three PNG comparisons, example-source links, evaluation status and contribution routes |
| Website graphic | A fictional workshop page with clearer offer, information hierarchy and next action |
| Writing graphic | A feature announcement that preserves supplied facts and removes unsupported claims |
| Code graphic | A specified empty-list repair with executable checks for the changed and preserved behavior |
| Community | Contribution guidance, community standards, support and security policies, issue forms and a PR template |
| Validation | Existing regression tests plus publication checks and generated-file freshness checks |
| Release tooling | Explicit manifest refresh, verified ZIP packaging, fixed archive metadata and SHA-256 checksum file |
| GitHub workflows | Read-only validation, optional bounded discovery, and manually requested release artifacts |

The graphics are authored demonstrations, not before-and-after results from controlled model runs. Their briefs, exact text and editable source live in [the showcase directory](../examples/showcase/README.md). They add no empirical quality claim to [the existing evaluation record](EVALUATION.md).

## How the release is checked

`python scripts/release_check.py` checks required publication files, prompt-copy equality, the byte manifest, generated outputs, local Markdown/HTML file links, the recorded PNGs and example code behavior. It also scans UTF-8 distribution files for a limited set of credential and build-path patterns. It does not contact remote URLs, validate every Markdown anchor, prove the absence of secrets or perform a security audit.

`python scripts/package_release.py --output-dir dist` runs those checks and builds `dist/slopward-5.0.1.zip` plus `dist/SHA256SUMS`. A release contains only eligible public files whose hashes match `MANIFEST.json`. Local caches, databases, credentials, private evaluation runs, build output and Git metadata are excluded by policy. New public source files require an explicit manifest refresh. Review that diff before committing it.

ZIP entries have sorted paths, a fixed timestamp, fixed file modes and no filesystem-specific metadata. Repeated packaging of identical inputs in the same Python/zlib environment produces identical archive bytes. Different compression-library versions are not promised to produce byte-identical ZIPs; the per-file SHA-256 manifest remains the content-integrity reference. None of these hashes is an authenticated signature.

The [machine-readable publication report](../data/publication-report.json) records the completed local checks and their limits. The previous [v5 release report](../data/release-report.json), [test log](../data/verification/tests.log), model responses and pilot judgments are retained as historical records. Their results are not relabeled as new runs.

## Compatibility and hosted CI

The source targets Python 3.10 and later. The GitHub workflow is configured for Ubuntu and Windows with Python 3.10 and 3.12. Local Linux tests and a configured Windows job are distinct evidence; the hosted matrix must run on the destination repository before reporting a GitHub CI success.

Node and FFmpeg remain optional for relevant integration checks. A missing runtime is reported or causes the corresponding optional test to skip. Generating new PNGs needs WeasyPrint and PyMuPDF; checking the shipped PNG manifest uses only Python's standard library. The images are rendered from HTML/CSS through a PDF layout, not captured from a running browser session.

The workflows use current versions documented by the official [checkout](https://github.com/actions/checkout), [setup-python](https://github.com/actions/setup-python), [cache](https://github.com/actions/cache) and [upload-artifact](https://github.com/actions/upload-artifact) repositories. Version tags can move; review action upgrades as a maintainer. Hosted Actions behavior has not been represented as locally verified.

## Publishing

Use [PUBLISH.md](PUBLISH.md) for repository settings and commands, and [RELEASE-CHECKLIST.md](RELEASE-CHECKLIST.md) before tagging a release. The package supplies no invented owner, repository URL, maintainer email, star count or passing-build badge.

Preparing this archive does not create or publish a GitHub repository. The manual release-artifacts workflow uploads a build artifact for review; it does not create a GitHub Release.
