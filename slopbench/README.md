# SlopBench

Measure what an AI produces with and without Slopward. Keep software correctness, observable task constraints, semantic review, preservation, latency and cost separate.

The starter corpus contains **60 original tasks**, with **five tasks in each of 12 domains**: writing, code, research, math/data, design, media, planning, learning, translation, conversation, business and handling untrusted source text. There are 36 generation tasks, 12 repairs and 12 already-good preservation controls. The 40 development and 20 validation cases are public; validation does not mean independent or sealed.

A separate [developer trial](pilot/README.md) includes 72 actual generated answers and blinded model judgments, with explicit limitations and no general efficacy claim. `STATUS.json` records the boundary between that smoke trial and unperformed independent cross-model validation. The [grading errata](ERRATA.md) records narrow corrections; the pilot retains its original corpus and raw results. `prompts/v4.txt` preserves the exact standalone prompt supplied with v4. The current default prompt is captured when a run is prepared, so later edits cannot silently change a prepared experiment.

Start with `python slopward.py bench validate`. See [the experiment guide](../docs/SLOPBENCH.md) for job export, actual response import, randomized review and interpretation.
