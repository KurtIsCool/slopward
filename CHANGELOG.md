# Changelog

## 5.0.2 · December 14, 2026

- Added a [one-paste practice task](docs/TRY.md) for GitHub and a matching offline copy button with a manual fallback.
- Simplified the first steps in the README. The default prompt and pilot evidence are unchanged.
- Pinned Actions to exact upstream commits and tested the example against both prompt surfaces.
- Fixed Windows handling of short temporary-directory names and UTF-8 prompt output when redirected.

See the [launch notes](docs/RELEASE-5.0.2.md).

## 5.0.1 — December 14, 2026

This patch prepares the repository for publication. The universal protocol and the original model-evaluation records retain their v5 bytes.

### Added

- Three before-and-after PNGs for a website, an announcement and a code repair, with editable HTML/CSS, fictional briefs and an explicit illustration disclosure.
- A README gallery, text descriptions and links to the example sources.
- Bug, quality and repository-suggestion issue forms; a pull-request template; support, community and security guidance.
- A local publication check covering required files, local file links, generated content, bounded credential patterns and manifest integrity.
- A release builder with an explicit public-source policy, fixed ZIP metadata, SHA-256 checksums and protection against publishing local runtime files.
- A manual GitHub Actions workflow that creates downloadable release artifacts without creating a repository release or pushing changes.

### Changed

- Validation workflows have read-only repository permissions, bounded runtimes, concurrency controls and current official Actions versions. Scheduled catalog discovery requires an explicit repository-variable opt-in.
- The offline start page and MCP server read the package version from `VERSION`.
- Content-integrity and symlink tests are separate, so lack of Windows symlink privileges can skip only the symlink check.
- Publishing instructions explain the source-folder layout, first commit, CI review and optional release attachment.

See [publication release notes](docs/RELEASE-5.0.1.md) and the [release checklist](docs/RELEASE-CHECKLIST.md). No hosted CI result or new model-efficacy result is implied by this patch.

## 5.0.0 — December 14, 2026

- Simplified the portable quality protocol and added a compact core plus 11 optional task modules.
- Added explicit artifact coverage gaps, composite review profiles and proposal comparison.
- Added SlopBench, knowledge evidence binding, and read-only Python, HTTP and MCP integrations.
- Recorded the developer pilot, original judgments and transparent grading errata.

See the [full v5 report](docs/RELEASE-5.md) and [evaluation status](docs/EVALUATION.md).
