# Slopward 5.0 — implementation and evidence status

The primary product is the standalone universal prompt. The optional engineering tools support measurable checks and reproducible evaluation. Implemented software is not itself evidence of improved AI output.

| Workstream | Implemented in v5 | Remaining evidence or capability |
| --- | --- | --- |
| Universal protocol | One standalone text/Markdown file; concrete completion criteria; proportional review; targeted repair; preservation and honest capability reporting | Representative independent evaluation across models, languages and tasks |
| Efficient context | 302-word compact core; 11 composable modules; exact character budgets; hashed manifests; duplicate/unknown module rejection | Model-specific token accounting and measured optimal context selection |
| Defect/craft knowledge | 25 contextual defects; 12 craft patterns; 18 instructional examples with preservation controls | Broader real-work cases and independent editorial evaluation |
| SlopBench | 60 public starter tasks; five experiment conditions; bound export/import; observable checks; blind pair packets; uncertainty, cost coverage and regression metrics | Provider-controlled execution, sealed external corpora, repeated sampling and human-calibrated evaluations |
| Actual output trial | 72 real agent-generated answers across baseline/v4/v5; two fresh-context blinded model reviews; raw data and known grading errata retained | Trial is a single-model developer smoke check with batching and unavailable sampling controls; no general efficacy estimate |
| Coverage | Per-artifact scopes and NOT_TESTED dimensions; unsupported formats explicitly require verification | Behavioral tests and semantic/rendered reviews specific to actual projects |
| Composite review | Multiple profiles, exact shared-gate deduplication, bound definitions and all profile hashes | Semantic conflict resolution beyond explicit fields and exact duplicate requirements |
| First-party parsers | Text integrity, Python/JavaScript syntax, finite JSON, media/container/manifest checks | More language parsers, document rendering, meaningful visual/audio critics; parsers are not hostile-input sandboxes |
| Repair | Separate narrow newline proposal plus bounded before/after comparison for external candidates; originals preserved | Autonomous semantic/creative repair with factual, voice and behavioral regression checks |
| Knowledge provenance | Source/scope/revision records, explicit rule conflicts, principle/evidence bindings, experimental selection; no upstream approved by default | Full source/license/permission reviews and actual comparable evaluation of external projects |
| Tool routing | Qualified/current evidence only; corpus/split/protocol cohorts; no rankings across incompatible studies | Real approved candidate tools and representative comparable cost/quality measurements |
| Discovery | Existing resumable SQLite crawler, pinned README links, 835-name retained snapshot | New exhaustive discovery is neither attempted nor claimed; live crawl coverage and upstream audits remain scoped work |
| Efficiency | Content-based check caching, bounded threads, prompt compaction; measured local synthetic cache workload | Real workload, provider-token, energy and latency measurements; no render-speed or universal quality multiplier |
| Integrations | Local Python API, loopback authenticated instruction HTTP API, read-only MCP stdio, repository CI configuration, offline copy page | Application-specific MCP validation, Windows and remote CI observation, browser rendering review |
| Release evidence | Exact artifact/config/engine/coverage bindings, fresh checks, reviewer evidence hashes; safer exclusive temporary writes | Signed identity and independently authenticated review; hashes establish bytes, not truth |
| Third-party execution | Existing opt-in pinned Docker contract retained, no host fallback | Disposable-VM live isolation testing and reviewed adapters; no Docker execution claimed |

## Next work should follow observed failures

1. Collect a permissioned, representative set of actual tasks with human review. Keep a sealed holdout outside the public repository.
2. Compare baseline, generic instruction, v4, v5 and verified v5 with fixed provider/model/settings, balanced compute and repeated tasks. Report missing/failed runs and cost.
3. Add failures without creating unfair graders. Review whether each check follows the task; preserve historical corpus hashes and disclose errata.
4. Promote a rule only for the scope supported by its evidence. Protect good originals, voice, multilingual register and user intent.
5. Implement additional parsers or integrations only for measured coverage needs. Keep the one-file experience simple.

No percentage target is presented as achieved. A prompt, a detector score, a self-assigned PASS, a repository count and our own software tests each answer different questions.
