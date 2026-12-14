#!/usr/bin/env python3
"""Validate seed records, regenerate the human-readable index and machine catalog."""
import argparse
import csv
import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO = re.compile(r'^[A-Za-z0-9][A-Za-z0-9-]*/[A-Za-z0-9_.-]+$')
CATEGORIES = {
    'multi-domain': 'Multi-domain anti-slop systems',
    'writing': 'Writing, editing and multilingual voice',
    'writing-lint': 'Prose linters and style diagnostics',
    'text-detection': 'Generated-text detection and research',
    'ui-design': 'UI, UX, web and product design',
    'motion-creative': 'Motion, creative direction and visual craft',
    'documents-slides': 'Documents, presentations and editorial layout',
    'code-lint': 'Code quality, linting and refactoring',
    'code-pr': 'Pull requests, commits and repository governance',
    'agent-workflow': 'Agent workflows and engineering safeguards',
    'filtering': 'Browser, search and social filtering',
    'media-detection': 'Image and video detection',
    'media-quality': 'Video and image quality evaluation',
    'audio-detection': 'Audio and music forensics',
    'provenance': 'Content provenance and authentication',
    'fact-eval': 'Factuality, evidence and hallucination checks',
    'model-research': 'Model behavior, data filtering and training research',
    'directories': 'Directories, taxonomies and survey indexes',
}

def seed_records(path=ROOT / 'data/seed.tsv'):
    with path.open(encoding='utf-8', newline='') as f:
        rows = list(csv.DictReader(f, delimiter='\t'))
    seen = set()
    for r in rows:
        name = r['repo']
        assert REPO.fullmatch(name) and name.split('/')[1] not in ('.', '..'), name
        assert name.lower() not in seen, f'Duplicate: {name}'
        seen.add(name.lower())
        assert r['category'] in CATEGORIES, r
        assert r['scope'] in ('core', 'adjacent'), r
        assert r['evidence'] in ('repository', 'topic', 'index'), r
        assert r['description'].strip(), r
        r['url'] = 'https://github.com/' + name
        if r['source'] == '-':
            assert r['evidence'] == 'repository', r
            r['source'] = r['url']
        assert r['source'].startswith('https://'), r
        r['review_date'] = '2026-12-12'
        r['runtime_verified'] = False
        r['license'] = None
    return sorted(rows, key=lambda r: (list(CATEGORIES).index(r['category']), r['repo'].lower()))

def catalog_output(rows):
    text = '# Repository catalog\n\nThe source snapshot is from December 12, 2026. These are discovery leads, not independently verified recommendations. Upstream instructions and code are not automatically loaded. [Return to Slopward](../README.md).\n'
    for cat, title in CATEGORIES.items():
        group = [r for r in rows if r['category'] == cat]
        text += f'\n## {title} ({len(group)})\n\n| Repository | Purpose | Scope | Evidence |\n| --- | --- | --- | --- |\n'
        for r in group:
            desc = r['description'].replace('|', '\\|')
            text += f"| [{r['repo']}]({r['url']}) | {desc} | {r['scope']} | [{r['evidence']}]({r['source']}) |\n"
    return text


def outputs(rows):
    count = Counter(r['scope'] for r in rows)
    candidates = json.loads((ROOT / 'data/candidates.json').read_text(encoding='utf-8'))
    known = {r['repo'].lower() for r in rows}
    new = {r['repo'].lower() for r in candidates if r['repo'].lower() not in known and not any(a.lower() in known for a in r.get('aliases', []))}
    template = (ROOT / 'docs/README.template.md').read_text(encoding='utf-8')
    values = {'VERSION': (ROOT / 'VERSION').read_text().strip(), 'TOTAL': str(len(known) + len(new)),
              'CURATED': str(len(rows)), 'CANDIDATES': str(len(new)),
              'CORE': str(count['core']), 'ADJACENT': str(count['adjacent'])}
    for key, value in values.items():
        template = template.replace('{{' + key + '}}', value)
    return template


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--check', action='store_true', help='fail if generated files are stale')
    a = p.parse_args()
    rows = seed_records()
    import io
    b = io.StringIO(newline='')
    writer = csv.DictWriter(b, fieldnames=list(rows[0]), lineterminator='\n')
    writer.writeheader(); writer.writerows(rows)
    files = {'README.md': outputs(rows), 'docs/CATALOG.md': catalog_output(rows), 'data/catalog.json': json.dumps(rows, indent=2, ensure_ascii=False) + '\n', 'data/catalog.csv': b.getvalue()}
    for name, content in files.items():
        path = ROOT / name
        if a.check:
            if not path.exists() or path.read_text(encoding='utf-8') != content:
                raise SystemExit(f'Stale generated file: {name}; run scripts/catalog.py')
        else:
            path.write_text(content, encoding='utf-8', newline='\n')
    print(f'{len(rows)} unique seed entries; {dict(Counter(r["scope"] for r in rows))}; {dict(Counter(r["evidence"] for r in rows))}')

if __name__ == '__main__': main()
