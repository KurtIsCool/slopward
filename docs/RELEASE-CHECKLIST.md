# Release checklist

Use this checklist for a reviewed commit. Building release files and publishing them are separate actions. The included workflow performs the build only.

## Content and evidence

- [ ] The root README explains how anyone can give `SLOPWARD.txt` to an AI before introducing optional tools.
- [ ] `SLOPWARD.txt` and `SLOPWARD.md` are identical, and the generated start page reflects current prompt components.
- [ ] The version, changelog, documentation, image paths, and package contents agree.
- [ ] Before/after PNGs are legible on GitHub and labeled as authored illustrations. Captions do not turn them into effectiveness claims.
- [ ] Quality claims distinguish software test results, synthetic checker fixtures, actual model runs, and human judgment. Material gaps remain visible.
- [ ] Frozen pilot files and original judgments are unchanged. Corrections are recorded separately in the errata.
- [ ] The release includes only material that may be redistributed, with appropriate license and attribution. No credentials or private evidence are present.

## Regenerate only after intentional edits

If source inputs changed, regenerate their outputs, inspect the diff, then refresh the manifest:

```bash
python scripts/catalog.py
python scripts/browser_catalog.py
python scripts/start_page.py
python scripts/package_release.py --refresh-manifest
```

Do not refresh a manifest merely to hide an unexplained mismatch. Review the changed files first. A source manifest establishes the bytes in the package, not the truth of its claims.

## Run the release checks

From the repository root:

```bash
python scripts/catalog.py --check
python scripts/browser_catalog.py --check
python scripts/start_page.py --check
python scripts/release_check.py
python -m unittest discover -s tests -v
python slopward.py bench validate
python slopward.py knowledge validate
python slopward.py lab --split validation
python slopward.py run --root examples/benchmarks/asset-clean --no-cache
python slopward.py run --root examples/benchmarks/evidence-clean --no-cache
python scripts/package_release.py --output-dir dist
```

- [ ] Required commands succeed on the reviewed files. Record any skipped optional tests and unavailable environments.
- [ ] In the destination repository, review the Linux/Windows Python 3.10/3.12 validation results for the release commit.
- [ ] Extract `dist/slopward-<VERSION>.zip` into a fresh directory and run `python scripts/release_check.py` there. `<VERSION>` means the literal contents of the root `VERSION` file.
- [ ] Open the extracted `START.html`, review the README image files, and inspect the archive contents.
- [ ] Verify the ZIP's SHA-256 against `dist/SHA256SUMS` with a local checksum tool. Preserve the reviewed checksum file with the ZIP.

The default packaging command verifies inputs and writes only to its output directory. It does not commit source changes, push to GitHub, or publish a release. Inspect the generated files before distributing them.

## Publish the reviewed files

- [ ] Follow [PUBLISH.md](PUBLISH.md) to create or update the intended repository, using its real account and visibility.
- [ ] Confirm the README, relative links, PNGs, issue forms, and required workflow checks render and work in that repository.
- [ ] Set a real private reporting route and enable private vulnerability reporting when available.
- [ ] Leave scheduled discovery disabled unless the owner chooses to set `SLOPWARD_ENABLE_SCHEDULED_DISCOVERY=true`.
- [ ] Prepare a GitHub Release for the reviewed commit with a version tag matching `VERSION`, a concise change summary, known limitations, the versioned ZIP, and `SHA256SUMS`.
- [ ] Review the draft and its assets before publishing. Confirm that downloads open correctly after publication.

Do not claim a remote workflow passed, a release was published, or a website was deployed without observing that result. Keep the actual release commit and validation results with the release notes.
