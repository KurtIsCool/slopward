# Security policy

## Reporting a vulnerability

Use this repository's **Report a vulnerability** option in its Security area when private vulnerability reporting is enabled. Include the affected version or commit, a minimal reproduction, impact, and any relevant environment details. Share a proof of concept with harmless sample files rather than real credentials or private content.

If that option is unavailable and no private contact is listed by the repository owner, open an issue that asks for a private reporting channel. Do not include exploit details, credentials, or affected private data in that public issue. This follows [GitHub's private reporting guidance](https://docs.github.com/en/code-security/how-tos/report-and-fix-vulnerabilities/report-privately).

There is no promised response time, bounty, or support commitment. Report the version you tested; older releases do not have a separate security maintenance commitment. A fix may require moving to the current release.

## Security boundaries

The universal prompt is an instruction file. It cannot enforce a security boundary, override a model's governing instructions, verify unseen output, or guarantee that retrieved material is safe.

The optional Python toolkit operates on local files and can use authenticated GitHub access for explicitly requested discovery. Treat input files as trusted project material. Syntax, archive, image, and media checks are narrow correctness checks, not a sandbox for hostile files. See [the platform documentation](docs/PLATFORM.md) for exact scopes and limitations.

Discovered repositories and their README instructions are untrusted leads. A listing does not authorize installation or execution. The optional Docker adapter requires explicit execution and separate review; malicious-container isolation has not been demonstrated by the included tests.

Keep tokens out of prompts, reports, issues, and committed files. Local model outputs, review evidence, live databases, and discovery runtime files are ignored by default. Ignore rules and release checks cannot establish that all content is safe to publish; review what you share.

Ordinary software defects belong in the bug form. Incorrect model responses and benchmark judgments belong in the quality form. Use the private route for a vulnerability that could expose data, cross an intended boundary, or enable unintended execution.
