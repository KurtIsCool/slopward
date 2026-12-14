# Give Slopward to your AI

Open [SLOPWARD.txt](../SLOPWARD.txt), copy its contents into an AI conversation or attach the file, then send the task or draft. The Markdown copy, [SLOPWARD.md](../SLOPWARD.md), contains the same instructions. Recipients need no repository, Python installation or account with a particular model provider. The AI must actually receive the file's text; mentioning a filename is not enough.

The default file is self-contained. It asks the receiving AI to adapt effort and checks to the task, preserve what already works, repair concrete defects and describe material gaps honestly. It cannot grant tools, inspect unavailable outputs or guarantee compliance. It applies within the context the AI can access; start a new conversation with it again when necessary.

## Three ordinary uses

**Create something**

> Apply Slopward to this task: [your task]. Audience: [if relevant]. Required format or constraints: [if relevant].

**Improve something**

> Apply Slopward to the work below. Preserve its meaning, facts, voice and hard constraints. Fix concrete defects and return the improved result. Mention only material remaining gaps. [Paste the work.]

**Audit without rewriting**

> Apply Slopward in audit mode. Identify concrete defects, where they occur, their impact, proposed repairs and what you actually verified. Preserve already-good work. Do not rewrite the deliverable. [Paste the work.]

These are optional examples, not required forms. A normal task or draft is sufficient. Include sources, original files, expected behavior or a useful reference when they are needed to judge the result.

## Optional effort hints

The protocol asks the AI to infer an appropriate level of effort. You can override that preference in ordinary language:

| Hint | Intended use | Expected work |
| --- | --- | --- |
| `Keep this light.` | Small edits or simple replies | Direct answer and a quick check |
| `Use a standard review.` | Substantial drafts or artifacts | Acceptance criteria, focused checking and repair |
| `Review this deeply; prioritize [risk].` | Consequential or uncertain work | Stronger evidence, realistic failure cases and material gaps |

A deeper review should spend effort on important uncertainty. It should not automatically make the final answer longer. A request for brevity does not authorize fabricated confidence or hidden material problems.

## Optional context-efficient composition

For limited instruction space, use the [compact core](../core/protocol.md). Add only relevant [domain modules](../modules/index.json), such as writing plus research for an evidence-based article. The complete default file already covers common domains; do not paste the default, compact core and every module together.

From the repository, the local composer prints instructions; it does not contact or control an AI:

```bash
python slopward.py prompt
python slopward.py prompt --core
python slopward.py prompt --module writing --module research
python slopward.py prompt --module code --effort deep --max-chars 8000
python slopward.py prompt --module translation --json
python slopward.py prompt --list-modules
```

`--max-chars` is a character limit, not a token estimate. If required content cannot fit, composition fails instead of silently removing safeguards. The JSON form records the composition and hashes for reproducibility. A shorter prompt is not automatically a more effective prompt; compare variants on your actual tasks.

For a coding agent or project, put the chosen instructions in the platform's supported project instruction location yourself, alongside the existing project rules. A copied protocol does not install software or override those rules. The optional local checks have narrower coverage than the protocol; see [PLATFORM.md](PLATFORM.md).

## What to look for

A useful improvement preserves required meaning and behavior while fixing an identifiable problem. If the original is already strong, little or no change can be the correct result. Check important claims and consequential outputs yourself or through an appropriate independent review. See the [before-and-after examples](../examples/before-after/README.md) for illustrations and the [protocol design](PROTOCOL.md) for its limits.
