# Discovery method, coverage and evidence

## Scope and snapshot

This project indexes public GitHub repository names relevant to preventing, diagnosing, evaluating or filtering low-quality AI output. It is neither a complete census of GitHub nor an open-source certification. Do not interpret popularity, authorship likelihood or a single pattern as quality.

The v2 snapshot contains 159 curated leads and 676 additional unreviewed candidate names (835 unique names across both layers). The original 144 leads are retained, with 15 additions observed through repository-specific documentation. Curated entries still have differing evidence levels; a repository-specific search result is not a source audit. The import in `data/imports/github-search-2026-12-12.tsv` records 865 public observations across 14 query/page results, deduplicated to 730 names. 54 of those names overlap the curated seed. Every imported row originated in the connected GitHub search interface and was labeled public by that interface. This observation does not establish present availability, code safety, fork relationships, licenses, or relevance; only public names and query evidence are exported. Some results are plainly unrelated keyword matches and remain intentionally unreviewed. The connector did not provide total counts, so these are partial observations, not closed query coverage. The container's direct REST API DNS resolution failed; the new REST crawler has not completed a live end-to-end run.

The original source indexes include [ai-slop](https://github.com/topics/ai-slop), [anti-slop](https://github.com/topics/anti-slop), [awesome-humanizer-skills](https://github.com/zhuyansen/awesome-humanizer-skills), [awesome-anti-slop](https://github.com/s04/awesome-anti-slop), [avoid-slop](https://github.com/shannhk/avoid-slop), [awesome-ai-slop-removal](https://github.com/ravsau/awesome-ai-slop-removal) and other entries in `data/queries.json`. Secondary indexes are discovery evidence, not independent verification. Search sources and descriptions of the curated subset are in `data/seed.tsv`.

## Persistent discovery

`python slopward.py discover --profile full --max-requests 500` creates `discovery-output/registry.sqlite3` and two human-readable JSON exports. The same command resumes the newest pending run with the same matrix, profile and code-search setting. If those settings change, it starts a distinct scope. Preserve the SQLite database and run one writer per output directory. Do not copy it mid-transaction; stop the process first. To merge an older public v1 candidate export, pass `--import-json path/to/candidates.json`.

- The seed and connector imports remain independent of the live queue. Imports are idempotent by file SHA-256.
- Repository search includes forks and zero-star projects. Code search is optional, uses the legacy REST endpoint, and has index, token and result limits.
- Search results are stored immediately. A page that exceeds 1,000 results or returns incomplete results is split by nonoverlapping creation dates; saturated single dates split by stars. Terminal gaps are recorded. Page order and star counts may change while crawling.
- Each page's candidate mutations, queue transitions and children are committed in one transaction. Pending tasks survive a crash. Stable GitHub numeric IDs merge observed renames; names reused with different IDs are retained historically. Forks are not treated as the same repo. Raw index links cannot establish public visibility. Unverified aliases do not overwrite confirmed display names.
- First pages and known README indexes precede later broad search pages. No minimum popularity threshold is applied. Network failure, invalid authentication or exhausted budgets pause the run, rather than silently skipping all remaining tasks. REST requests are paced separately for core, repository and code search and respect rate-limit headers and backoff. Off-API redirects are refused to avoid forwarding credentials.
- `auto` uses a full scan first, then recent `pushed` dates with a two-day overlap. Full reconciliation is attempted after 30 days; topic and description changes without pushes may only appear in full scans. Incomplete/failed tasks from the previous scope are retried on incremental runs. Legacy code search is normally full-only; failed code tasks can be retried. Historical gaps remain in the database. Incremental does not mean a complete snapshot.
- `--mode full` requests a full reconciliation when no same-scope task is pending; `--mode incremental` uses the last run's start date and falls back to full on a fresh database. `--snapshot-only` imports the bundled observations and exports without network access; it does not run the crawler.
- `--max-seconds` is checked at task boundaries; a request/retry can outlast that boundary. Ctrl+C is safe between committed transactions. Exit 0: finite scope finished (or snapshot-only). 1: finished with gaps. 2: paused with pending work. Unexpected errors are errors, not passes.

Run with `GH_TOKEN` or `GITHUB_TOKEN` in the environment; local GitHub CLI can supply a token after `gh auth login` (`$env:GH_TOKEN = gh auth token` in PowerShell; `export GH_TOKEN="$(gh auth token)"` in bash). Use least privilege; never paste tokens into a chat, log, command argument, report or repo. Without authentication repository search is much more limited. The optional code-search pass may not work with some installation tokens.

## Outputs and review

`data/catalog.json` / `catalog.csv` are generated from the curated TSV. `data/candidates.json` and `discovery-report.json` are the bundled discovery snapshot. Live runs generate the same-named exports under `discovery-output/` and keep the SQLite database. `historical_gap_tasks` counts past failed/partial observations, not currently unresolved unique gaps. `task_states` describes the selected run. `public_rest_metadata_count` counts REST-confirmed public records, not public connector observations. `triage_priority` is a name/source-based review-order hint, never an effectiveness, security or trust score. No automated promotion occurs.

Use `python slopward.py find "search words" --scope candidate --candidates discovery-output/candidates.json` to examine leads. Use `python slopward.py inspect owner/repo --tree` to resolve a canonical repo, pin its default-branch commit, collect README digest and interesting source paths, and record API license metadata. Metadata is not a license review; inspect the files yourself. The inspector does not execute or install anything. A missing or truncated tree is not a clean audit.

To regenerate the offline browser catalog after discovery, run `python scripts/browser_catalog.py --candidates discovery-output/candidates.json --output discovery-output/index.html`.

## Efficiency measurements

`data/benchmark.json` records two local synthetic persistence runs. At 2,400 records the SQLite implementation was slightly slower than a conservative full-JSON baseline; at 8,000 records it ran 2.56x faster on this machine. Full JSON export counts fell from 200 to 1 in the larger run, and candidate JSON serialization fell from roughly 172 MB to 3.3 MB. The latter is not total disk I/O; the database also writes transaction pages. Network time, GitHub rate limits, storage and dataset differences dominate actual full-crawl timing. Reproduce with `python scripts/benchmark.py` (80 pages by default) or `PYTHONPATH=scripts python -c 'from benchmark import run; print(run(200,40))'` on a POSIX shell.

## GitHub Actions

Scheduled runs use the full repository scope (code search opt-in). Each attempts to restore its previous public SQLite database from a GitHub Actions cache and uploads a fresh report, browser snapshot, candidate export and database. GitHub cache eviction, scheduled workflow settings, token permissions and runner interruptions can prevent continuity. Keep local copies of the database. No workflow publishes candidate names automatically into the curated TSV, executes third-party code, or pushes changes. The workflow configuration is included but has not run on a remote repository in this session.

## Search limitations

GitHub can omit public records because of indexing rules, access restrictions, search timeouts and query caps. README traversal is bounded to a fixed list of indexes; it follows repository URLs as leads, not all plaintext references or offsite content. The catalog cannot establish a universal definition of slop or guarantee every matching repo. An empty result is not proof of absence. Private repositories are outside scope. Review the actual outputs and keep negative controls before deploying quality rules.

References: [REST search](https://docs.github.com/en/rest/search/search), [repository query qualifiers](https://docs.github.com/en/search-github/searching-on-github/searching-for-repositories), [fork search](https://docs.github.com/en/search-github/searching-on-github/searching-in-forks), [rate limits](https://docs.github.com/en/rest/using-the-rest-api/rate-limits-for-the-rest-api).
