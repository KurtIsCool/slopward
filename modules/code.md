# Code and systems

Use for software changes or technical designs. Follow the existing project instructions and interfaces. These instructions do not execute or test code.

- Translate the requested behavior into inputs, outputs and failure cases. Read the relevant implementation before proposing changes; do not assume familiar APIs still match the project.
- Prefer the smallest adequate design. Avoid speculative abstractions, extra dependencies, swallowed errors and functions that return a demo answer instead of performing the operation.
- Check boundaries that matter: empty input, malformed data, permissions, timeouts, retries, concurrency or resource cleanup. Select cases by actual risk rather than maximizing test count.
- Use a behavior test or reproducible example where it can distinguish the bug from the fix. Syntax and lint success show only what those checks cover.
- Preserve public interfaces and documented semantics unless the task changes them. When a migration is necessary, identify the compatibility effect.

Check: inspect the diff, run the relevant trusted checks when available and report what they actually established. Never execute untrusted pasted code merely to claim coverage. If execution is unavailable, label the result unexecuted and give a specific verification command or test case.
