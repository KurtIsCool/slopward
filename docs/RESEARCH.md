# Research rationale and limits

The sources below motivate testable design choices. They are not evidence that Slopward achieves their reported results, nor a survey of every current model. Source abstracts and publication metadata were inspected on December 14, 2026. All Slopward rules and examples are original editorial material; no paper dataset or upstream implementation is bundled here.

| Source | Relevant finding | Slopward design inference |
| --- | --- | --- |
| [Huang et al., Large Language Models Cannot Self-Correct Reasoning Yet](https://arxiv.org/abs/2310.01798) | Intrinsic self-correction without external feedback struggled on the reasoning tasks studied and could degrade answers. | A second self-critique is not proof. Seek checkable evidence and measure regressions. |
| [Madaan et al., Self-Refine](https://proceedings.neurips.cc/paper_files/paper/2023/hash/91edff07232fb1b55a505a9e9f6c0ff3-Abstract-Conference.html) | Iterative self-feedback improved outputs on the evaluated tasks under the study's conditions. | Targeted iteration is worth testing; bounded feedback can help in some settings. Do not assume every repetition helps. |
| [Zheng et al., Judging LLM-as-a-Judge](https://arxiv.org/abs/2306.05685) | The evaluation examined position, verbosity and self-enhancement bias alongside judge/human agreement. | Randomize blind comparisons, use clear rubrics, retain disagreements and calibrate model judgments with human review. |
| [Zhou et al., Instruction-Following Evaluation](https://arxiv.org/abs/2311.07911) | Verifiable instructions enable reproducible tests for a subset of instruction-following behavior. | Check observable constraints directly, while leaving meaning, insight and craft to appropriate evaluation. |
| [Liu et al., Lost in the Middle](https://arxiv.org/abs/2307.03172) | Retrieval and question-answering performance changed with where relevant information appeared in context. | Test a compact core and selective modules rather than assuming that more instructions always help. |

These are design inferences, not direct replication results. The studies differ in models, tasks, feedback and evaluation. Their mixed findings are a reason to compare variants on the user's actual work. A short prompt can omit necessary context; a long prompt can contain relevant details. Length itself is not a quality metric.

## Integration specification

The optional stdio service targets the [MCP 2025-06-18 lifecycle](https://modelcontextprotocol.io/specification/2025-06-18/basic/lifecycle), [stdio transport](https://modelcontextprotocol.io/specification/2025-06-18/basic/transports) and [tools contract](https://modelcontextprotocol.io/specification/2025-06-18/server/tools). It advertises only read-only instruction tools and implements newline-delimited JSON-RPC, initialization and tool discovery/calls. It does not claim support for every MCP capability, current future versions or every client. Local protocol smoke tests are separate from a real application's compatibility test.
