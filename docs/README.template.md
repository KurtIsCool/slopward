# Slopward

**Ask your AI to check its work without rewriting your voice.**

Slopward is a free, copyable prompt for writing, coding, research, design and everyday tasks. It asks your AI to check the result against your brief, keep what works and flag what it couldn't verify. No Slopward account, installation or Python required.

**[Try a one-paste example](docs/TRY.md)** · **[Get the plain prompt](SLOPWARD.txt)** · [See the evidence](docs/EVALUATION.md)

## Try it on your own work

1. Copy [SLOPWARD.txt](SLOPWARD.txt) or attach it to a fresh AI chat.
2. Add your task or a draft you can safely share with that service.
3. Check the result against the original. Pay attention to numbers, exceptions and words like *not*.

For example:

> Tighten the notice below. Keep the Friday deadline and the rule that walk-ins are not accepted. Return only the revised notice.

Want to check a draft without changing it? Ask: **“Point out what my draft gets wrong or leaves out. Don't rewrite it.”**

For offline copying, download and extract the release ZIP, then open **START.html**. The page includes a fictional practice task and optional focused prompts. The AI itself still runs in the service you choose.

[Quick guide](docs/MASTER_PROMPT.md) · [Markdown prompt](SLOPWARD.md) · [What's new](docs/RELEASE-5.0.2.md)

## Before and after

These are **illustrative edited examples**, built from fictional briefs. They show the quality standard Slopward asks an AI to follow. They are not measured model results or a guarantee that applying the prompt produces these exact changes. Both sides use the same supplied facts and requirements.

### Website: make the offer and next step clear

The edit brings the workshop, time, location, price and reservation action into a clear hierarchy. It adds no invented reviews, discounts or success statistics.

![Before and after a fictional workshop website: the revised page makes the activity, time, place, price and next action easy to find.](docs/assets/before-after-website.png)

### Writing: keep the facts, remove unsupported promises

The announcement retains the launch date, feature, instructions and plan inclusion while making the reader's next step explicit.

![Before and after a feature announcement: promotional claims become a direct explanation of what changes, when it is available and how to use it.](docs/assets/before-after-writing.png)

### Code: repair the actual failure

The example fixes an empty-list case while retaining the specified result for nonempty input. The supplied fixture check exercises both behaviors.

![Before and after a Python mean function: the repaired version returns None for an empty list and preserves numeric results for nonempty lists.](docs/assets/before-after-code.png)

[Editable HTML, briefs and rendering instructions](examples/showcase/README.md) · [18 additional instructional examples, including preservation controls](examples/before-after/README.md)

## The quality standard

- **Concrete quality criteria.** Check what the deliverable must contain, do and preserve.
- **Adaptive effort.** A quick edit stays quick; difficult work gets deeper checks when useful.
- **Preservation.** Protect facts, negations, interfaces, voice, dialect and already-good work.
- **Composable guidance.** A compact core and 11 task modules are available for advanced use.
- **Honest coverage.** Reports show which artifact dimensions were checked and which remain unverified. Unsupported files produce `NEEDS_VERIFICATION`.
- **Safer repairs.** Compare a proposed edit with the original before applying it. Deterministic checks do not certify semantic preservation.
- **SlopBench.** Prepare controlled comparisons, import actual model responses, measure observable constraints, randomize blind comparisons and retain unresolved judgments.

In the 24-task pilot, the baseline and Slopward both passed all explicit checks. That test did not establish a quality advantage. Software tests, public benchmark fixtures, illustrative rewrites and real model evaluations are reported separately. See [evaluation status](docs/EVALUATION.md).

## Publish or maintain this repository

Version **{{VERSION}}** adds the one-paste example and an offline practice mode. The original protocol and frozen v5 pilot are unchanged.

[Publishing guide](docs/PUBLISH.md) · [Release checklist](docs/RELEASE-CHECKLIST.md) · [Changelog](CHANGELOG.md) · [Support](SUPPORT.md)

## Optional developer tools

Python 3.10+; no Python package dependencies for the core tools. Node is optional for JavaScript syntax checks. FFmpeg/FFprobe are optional for media checks. Regenerating the showcase PNGs separately requires WeasyPrint and PyMuPDF; viewing them or checking their recorded integrity does not. Run these commands from the extracted repository:

```bash
python slopward.py prompt
python slopward.py prompt --module writing --module research --json
python slopward.py bench validate
python slopward.py plan --root examples/benchmarks/text-clean
python slopward.py run --root examples/benchmarks/text-clean --no-cache
python slopward.py knowledge validate
python -m unittest discover -s tests -v
```

[Platform](docs/PLATFORM.md) · [Coverage](docs/COVERAGE.md) · [Repairs](docs/REPAIRS.md) · [SlopBench](docs/SLOPBENCH.md) · [SDK, API, MCP and CI](docs/INTEGRATIONS.md) · [Migration](docs/MIGRATION-5.md)

The engine checks declared local artifacts, caches unchanged checks, composes multiple review profiles and binds release evidence to exact inputs. A passing syntax check is not functional verification. A file hash is not a truth judgment. The optional read-only API and MCP service compose instructions; they do not run models or edit your project.

## Knowledge that can improve over time

[Taxonomy](knowledge/taxonomy.json), [craft patterns](knowledge/craft-patterns.json) and [principle cards](knowledge/principles.json) connect a defect to its context, a legitimate counterexample, a repair and an appropriate check. [The knowledge workflow](docs/KNOWLEDGE.md) retains provenance, explicit conflicts, licensing uncertainty and evidence before promoting external rules.

The catalog is available separately: **{{TOTAL}} distinct names**, including {{CURATED}} curated leads ({{CORE}} core / {{ADJACENT}} adjacent) and {{CANDIDATES}} additional unreviewed candidates. This retains the **December 12, 2026 source snapshot**; it is not a fresh crawl or a completeness claim.

[Searchable offline catalog](docs/index.html) · [Readable catalog](docs/CATALOG.md) · [JSON](data/catalog.json) · [CSV](data/catalog.csv) · [Discovery evidence](data/discovery-report.json) · [Methodology](docs/METHODOLOGY.md)

Six upstream README revisions have recorded inspections; none is empirically approved. No discovered repository is automatically installed, executed or added to your prompt. Search names, stars, source citations and passing our own tests are not proof of efficacy.

## Contribute

Bring a specific failure, a legitimate counterexample, the intended outcome and reproducible evidence. Compare changes against baseline and the existing protocol, including preservation and cost. Do not copy private work into public fixtures without permission. See [CONTRIBUTING.md](CONTRIBUTING.md), [community standards](CODE_OF_CONDUCT.md), [security guidance](SECURITY.md), [roadmap](docs/ROADMAP.md) and [research rationale](docs/RESEARCH.md).

Original Slopward material is MIT licensed. Linked projects retain their own licenses. Quality is judged against the task; Slopward does not detect or hide AI authorship.
