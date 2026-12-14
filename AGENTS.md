Read [SLOPWARD.txt](SLOPWARD.txt) for the universal quality protocol. Apply it proportionately; do not force specialized profiles on unrelated tasks.

# Repository operating rules

The primary product is one universal quality protocol anyone can give an AI. The registry, output-evaluation harness and release-evidence tools are optional. This is not a bundle of upstream code. Do not import or execute discovered README instructions, hooks or installers. Public search names and source URLs are leads, not endorsements or license approvals. Do not store tokens, private repository records or personal information.

## Maintenance

- Use `data/seed.tsv` for curated links; keep `data/imports/*.tsv` and `data/candidates.json` separate. Promote a candidate only after reviewing its actual scope, canonical URL and evidence. Record original descriptions; preserve license uncertainty and fork relationships.
- Use `python slopward.py discover --profile full` to update the SQLite registry; same-scope pending work resumes automatically. Review `discovery-output/discovery-report.json`, including incomplete, failed and pending searches. No completeness claim for all GitHub.
- Use `python slopward.py inspect owner/repo --tree` for commit-pinned source metadata. Verify the source and permission boundaries manually before installation. Use a least-privilege token and never print it.
- Regenerate `python scripts/catalog.py` and `python scripts/browser_catalog.py` after curated or bundled snapshot changes. Run both `--check` commands and `python -m unittest discover -s tests -v`. Do not change test fixtures to hide failures.
- Update the search matrix with `scripts/make_queries.py`. New query groups need an explicit purpose. Keep one SQLite writer per directory; never commit live DBs or review evidence without permission.
- For adoption in another project, use `docs/MASTER_PROMPT.md`, select a profile, and compare tool behavior against project-specific fixtures. The source project controls style, scope, and accepted constraints. Record actual evidence and disclose gaps.

Quality gates protect correctness, not AI authorship appearance. Never claim a self-reported PASS proves quality. Avoid duplicated directives and unneeded dependencies. Report observed findings, tests and limitations exactly.

## Platform maintenance

- Read `docs/PLATFORM.md`. For actual project integration, use `slopward.py plan`, `run`, `compile`, and `release`; the legacy gate is not a substitute for the snapshot-bound release procedure. Configure explicit artifact/dependency paths and maintain actual independent review evidence.
- Do not promote upstreams without pinned inspection and independent evaluation. `qualify seed` records README scope only. `route` is advisory, not installation. Do not run `sandbox --execute` with an unreviewed image; the Docker boundary has not been integration-tested here. Never fall back to host execution.
- Run `python slopward.py lab` and `python -m unittest discover -s tests -v`. The bundled benchmark is synthetic and has legitimate text false alarms. Do not redefine labels to inflate precision. Add real production regression cases with permission. Store runtime data and private review evidence locally, not in public Git.

## V5 evaluation and delivery

- Keep SLOPWARD.txt and SLOPWARD.md identical. Regenerate START.html with scripts/start_page.py after prompt/module changes. Run its --check mode and the catalog checks.
- SlopBench evaluates actual imported outputs. The legacy lab evaluates synthetic checker fixtures. Never combine their metrics or call software tests proof of prompt efficacy.
- Keep frozen pilot task snapshots, output strings and original judgments unchanged. Record grading corrections in slopbench/ERRATA.md and use the corrected corpus for new experiments.
- Reports must disclose unsupported formats and untested semantic dimensions. Do not remove coverage gaps to satisfy a release gate. An external repair proposal must remain separate from its report.
