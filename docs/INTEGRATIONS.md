# Integrations

Most people only need the standalone prompt. The integrations below make the same instructions and local checks accessible to existing workflows. They do not add model intelligence, generate answers, install upstream tools or claim to clean every defect.

## Portable prompt and project instructions

```bash
python slopward.py prompt
python slopward.py prompt --core
python slopward.py prompt --module writing --module research
python slopward.py prompt --module code --effort deep --max-chars 9000 --json
python slopward.py prompt --list-modules
```

Modules are explicit for the compiler; the standalone instructions ask the AI to choose relevant lenses itself. Composition uses the compact core when modules are supplied, rejects duplicates and unknown names, and refuses a budget that would truncate required text. Characters are measured directly; no token estimate is presented as exact usage.

Paste the complete default protocol or selected composition into your AI's supported instruction area. For a repository, add a clearly delimited section to the existing instruction file after checking conflicts. Preserve existing project rules. The files are portable text, not a universal install mechanism; each AI product decides how attachments and project instructions are applied.

## Local Python API

Run with the extracted repository on Python's module path:

```python
from slopward_api import build_prompt, list_modules, plan_project, check_project

prompt = build_prompt(modules=["code", "research"], max_chars=9000)
print(prompt["text"])
print(prompt["sha256"])
plan = plan_project("/path/to/project")
report = check_project("/path/to/project", jobs=4)
```

`build_prompt` returns the text, component hashes, character count and composition options. `check_project` performs the same built-in checks as the CLI with no persistent cache. It may invoke local parser binaries such as Node or FFmpeg for declared artifact types; it does not execute project JavaScript or Python. Inputs are trusted local files, not a hostile-file security sandbox. Reports preserve unverified semantic and behavioral dimensions.

## Read-only local HTTP API

Set `SLOPWARD_API_TOKEN` locally to a randomly generated value with at least 24 non-whitespace ASCII characters. Do not paste credentials into chat or commit them. Then start:

```bash
python slopward.py serve --port 8765
```

Requests require `Authorization: Bearer <your local token>`. Endpoints:

| Method | Path | Result |
| --- | --- | --- |
| GET | `/v1/modules` | Available bundled module names |
| GET | `/v1/prompt` | Default prompt and content manifest |
| POST | `/v1/compose` | Prompt composed from a JSON object with `modules`, `compact`, `effort`, `max_chars` |

Example request body: `{"modules":["writing","research"],"effort":"standard"}`. The API binds only `127.0.0.1`, requires a matching loopback Host and token, rejects browser Origin headers, limits request size and does not log request bodies or credentials. It exposes no file path, shell command, model API, artifact editing or upstream installation endpoint. It is a local instruction service, not a public production server. Stop it with Ctrl+C.

## MCP stdio

Start with `python /absolute/path/to/slopward.py mcp`. Add the following to a client that supports subprocess MCP servers, adjusting the paths and Python command for your machine:

```json
{
  "mcpServers": {
    "slopward": {
      "command": "python",
      "args": ["/absolute/path/to/slopward.py", "mcp"]
    }
  }
}
```

Client configuration formats vary; this is a common illustrative structure, not a verified configuration for every application. The service targets protocol version `2025-06-18`, negotiates initialization, and exposes `slopward_modules` and `slopward_compose`. Both are read-only. No sampling or remote execution is provided. Automated tests exercise initialization, discovery, composition, invalid requests and actual stdio framing. Real third-party client compatibility remains to be verified in that client.

## CI

The included `.github/workflows/validate.yml` checks this repository's tests, generated documentation, benchmark fixture structure and knowledge structure. It does not run paid model evaluations. For another project, make declared artifact checks a separate CI step and read the report's coverage:

```bash
python /path/to/slopward/slopward.py run --root . --no-cache --output slopward-run.json
```

Exit 1 means blockers or verification gaps requiring attention; exit 2 means invalid input or a command error. Exit 0 does not replace semantic review or release approval. Use the snapshot-bound release workflow with real reviewer evidence when your project needs that gate. Avoid uploading private task text or model responses as public CI artifacts.

The v5 package was locally tested in the build environment. The workflow configuration is included; remote GitHub Actions and Windows execution are not claimed as observed runs unless the release report explicitly records them.
