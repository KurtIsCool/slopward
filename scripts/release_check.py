#!/usr/bin/env python3
"""Check public release files without modifying them or contacting remote services.

Checks local file links, generated content, the byte manifest and a few bounded
credential patterns. Does not certify security, model efficacy or hosted CI.
"""
import argparse
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import subprocess
import sys
from urllib.parse import unquote, urlsplit

from package_release import ROOT, version, verified_snapshot

REQUIRED = (
    'README.md', 'LICENSE', 'VERSION', 'AGENTS.md', 'SLOPWARD.txt', 'SLOPWARD.md',
    'START.html', 'START-HERE.txt', 'CHANGELOG.md', 'CONTRIBUTING.md', 'SECURITY.md',
    'SUPPORT.md', 'CODE_OF_CONDUCT.md', '.editorconfig', '.gitattributes', '.gitignore',
    '.github/workflows/validate.yml', '.github/workflows/discover.yml',
    '.github/workflows/release-artifacts.yml', '.github/pull_request_template.md',
    '.github/ISSUE_TEMPLATE/config.yml', '.github/ISSUE_TEMPLATE/bug.yml',
    '.github/ISSUE_TEMPLATE/quality.yml', '.github/ISSUE_TEMPLATE/repository.yml',
    'docs/PUBLISH.md', 'docs/RELEASE-CHECKLIST.md', 'docs/EVALUATION.md',
    'examples/showcase/README.md', 'scripts/render_showcase.py',
    'docs/assets/before-after-website.png', 'docs/assets/before-after-writing.png',
    'docs/assets/before-after-code.png', 'docs/assets/showcase-manifest.json',
)
SECRET_PATTERNS = (
    ('GitHub credential', re.compile(r'\bgh[pousr]_[A-Za-z0-9]{36,}\b')),
    ('GitHub fine-grained credential', re.compile(r'\bgithub_pat_[A-Za-z0-9_]{60,}\b')),
    ('API credential', re.compile(r'\bsk-[A-Za-z0-9_-]{32,}\b')),
    ('private key', re.compile(r'(?m)^-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----')),
    ('build workspace or private attachment identifier',
     re.compile(r'/workspace[/]scratch/|libfile_[0-9a-f]{24,}|file_00000000[0-9a-f]{16,}')),
)


class HTMLLinks(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []

    def handle_starttag(self, tag, attrs):
        for key, value in attrs:
            if key in {'href', 'src', 'poster'} and value:
                self.links.append(value)


def markdown_links(content):
    """Read ordinary inline/reference links, ignoring fenced examples and inline code."""
    lines = []
    fence = None
    for line in content.splitlines():
        match = re.match(r'^\s*(`{3,}|~{3,})', line)
        if match:
            mark = match.group(1)
            if fence is None:
                fence = mark[0]
            elif mark[0] == fence:
                fence = None
            continue
        if fence is None:
            lines.append(line)
    value = re.sub(r'`+[^`\n]*`+', '', '\n'.join(lines))
    links = re.findall(r'!?\[[^\]\n]*\]\(([^)\n]+)\)', value)
    links.extend(re.findall(r'^\s*\[[^\]\n]+\]:\s*(\S+)', value, flags=re.M))
    return [link.strip().split(' "', 1)[0].strip('<>') for link in links]


def local_link_error(root, source, target, public_files=None):
    parsed = urlsplit(target)
    if parsed.scheme or parsed.netloc or not parsed.path:
        return None
    path = unquote(parsed.path)
    if '{{' in path or '<' in path:
        return None
    # Compare two resolved paths even when Windows TEMP uses an 8.3 prefix.
    root = Path(root).resolve()
    # This file generates README.md, so its links are relative to repository root.
    parent = root if source == 'docs/README.template.md' else (root / source).parent
    resolved = ((root / path.lstrip('/')) if path.startswith('/') else (parent / path)).resolve()
    if resolved != root and root not in resolved.parents:
        return f'{source}: local link escapes the repository: {target}'
    if not resolved.exists():
        return f'{source}: missing local link target: {target}'
    if public_files is not None:
        relative = resolved.relative_to(root).as_posix()
        if resolved.is_dir():
            prefix = '' if relative == '.' else relative + '/'
            included = any(name.startswith(prefix) for name in public_files)
        else:
            included = relative in public_files
        if not included:
            return f'{source}: local link target is not included in the public release: {target}'
    return None


def run_checks(root=ROOT):
    root = Path(root).resolve()
    errors = []
    checks = []
    not_run = []
    snapshot = {}
    try:
        current_version = version(root)
        snapshot = verified_snapshot(root)
        checks.append(f'Byte manifest matches {len(snapshot) - 1} public source files')
    except (ValueError, OSError, json.JSONDecodeError) as exc:
        current_version = None
        errors.append(str(exc))
    required = list(REQUIRED)
    if current_version:
        required.append(f'docs/RELEASE-{current_version}.md')
    for name in required:
        if not (root / name).is_file():
            errors.append(f'Missing release file: {name}')
    try:
        if (root / 'SLOPWARD.txt').read_bytes() != (root / 'SLOPWARD.md').read_bytes():
            errors.append('SLOPWARD.txt and SLOPWARD.md differ')
        else:
            checks.append('Plain-text and Markdown protocol copies are identical')
    except OSError as exc:
        errors.append(str(exc))
    links_checked = 0
    text_files_scanned = 0
    for name, raw in snapshot.items():
        try:
            content = raw.decode('utf-8')
        except UnicodeDecodeError:
            continue
        text_files_scanned += 1
        for label, pattern in SECRET_PATTERNS:
            if pattern.search(content):
                errors.append(f'Potential {label} in {name}; inspect without exposing the value')
        if name.endswith('.md'):
            links = markdown_links(content)
        elif name.endswith('.html'):
            parser = HTMLLinks()
            parser.feed(content)
            links = parser.links
        else:
            continue
        for target in links:
            parsed = urlsplit(target)
            if parsed.scheme or parsed.netloc or not parsed.path:
                continue
            links_checked += 1
            problem = local_link_error(root, name, target, snapshot)
            if problem:
                errors.append(problem)
    if snapshot:
        checks.append(f'Inspected {links_checked} local file links (remote URLs and fragment IDs not checked)')
        checks.append(f'Scanned {text_files_scanned} public UTF-8 files for bounded credential and build-path patterns')
    else:
        not_run.append('Local file links: requires a verified byte manifest')
        not_run.append('Credential and build-path scan: requires a verified byte manifest')
    for script, arguments in (
        ('scripts/catalog.py', ['--check']),
        ('scripts/browser_catalog.py', ['--check']),
        ('scripts/start_page.py', ['--check']),
        ('scripts/render_showcase.py', ['--check']),
        ('examples/showcase/check_code_example.py', []),
    ):
        if not (root / script).is_file():
            errors.append(f'Missing verification script: {script}')
            continue
        try:
            result = subprocess.run([sys.executable, '-B', str(root / script), *arguments],
                                    cwd=root, capture_output=True, text=True,
                                    encoding='utf-8', errors='replace', timeout=60)
            if result.returncode:
                detail = (result.stderr or result.stdout).strip()[-1200:]
                errors.append(f'{script} failed: {detail}')
            else:
                checks.append(f'{script} {" ".join(arguments)} passed'.strip())
        except (OSError, subprocess.TimeoutExpired) as exc:
            errors.append(f'{script}: {exc}')
    return {
        'schema': 1, 'version': current_version,
        'status': 'PASS' if not errors else 'BLOCKED',
        'checks': checks, 'not_run': not_run, 'errors': errors,
        'scope': 'Local publication checks only; not a security audit, hosted CI run or model-quality benchmark.',
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--json', action='store_true', help='print the report as JSON')
    args = parser.parse_args()
    result = run_checks()
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print(f'Publication checks: {result["status"]}')
        for check in result['checks']:
            print(f'  OK: {check}')
        for check in result['not_run']:
            print(f'  NOT_RUN: {check}')
        for error in result['errors']:
            print(f'  ERROR: {error}')
        print(result['scope'])
    return 1 if result['errors'] else 0


if __name__ == '__main__':
    raise SystemExit(main())
