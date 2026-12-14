"""Build portable instructions from explicit, local, first-party components.

This composes text. It neither calls an AI nor verifies any AI output.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
EFFORTS = ('adaptive', 'light', 'standard', 'deep')


def available_modules():
    return sorted(p.stem for p in (ROOT / 'modules').glob('*.md'))


def compose(modules=None, compact=False, effort='adaptive', max_chars=24000):
    """Return text, hashes and actual character count; never truncate instructions."""
    if modules is None:
        modules = []
    if not isinstance(modules, list) or any(not isinstance(x, str) for x in modules):
        raise ValueError('modules must be a list of module names')
    if len(modules) != len(set(modules)):
        raise ValueError('duplicate module names')
    if type(compact) is not bool or effort not in EFFORTS:
        raise ValueError('invalid compact flag or effort')
    if type(max_chars) is not int or not 100 <= max_chars <= 100000:
        raise ValueError('max_chars must be an integer from 100 to 100000')
    unknown = set(modules) - set(available_modules())
    if unknown:
        raise ValueError('unknown modules: ' + ', '.join(sorted(unknown)))
    # Explicit modules use the compact core so domain advice is not repeated.
    source = ROOT / ('core/protocol.md' if compact or modules else 'SLOPWARD.txt')
    parts = [source.read_text(encoding='utf-8').rstrip()]
    sources = [source]
    for name in modules:
        p = ROOT / 'modules' / (name + '.md')
        parts.append(p.read_text(encoding='utf-8').rstrip())
        sources.append(p)
    if effort != 'adaptive':
        parts.append('Requested review effort: ' + effort + '. Apply it proportionately; '
                     'preserve the task requirements and disclose material verification gaps.')
    text = '\n\n'.join(parts) + '\n'
    if len(text) > max_chars:
        raise ValueError(f'complete prompt needs {len(text)} characters; budget is {max_chars}; '
                         'increase the budget or select fewer modules')
    return {
        'schema': 1, 'status': 'INSTRUCTIONS_COMPOSED', 'text': text,
        'modules': modules, 'compact': compact or bool(modules), 'effort': effort,
        'characters': len(text), 'sha256': hashlib.sha256(text.encode('utf-8')).hexdigest(),
        'components': [{'path': p.relative_to(ROOT).as_posix(),
                        'sha256': hashlib.sha256(p.read_bytes()).hexdigest()} for p in sources],
        'notice': 'Instructions only. No model was called or output quality verified. '
                  'Character counts are not token counts.'
    }


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--core', action='store_true', help='use the compact core')
    p.add_argument('--module', action='append', default=[], choices=available_modules())
    p.add_argument('--effort', choices=EFFORTS, default='adaptive')
    p.add_argument('--max-chars', type=int, default=24000)
    p.add_argument('--json', action='store_true')
    p.add_argument('--list-modules', action='store_true')
    a = p.parse_args(argv)
    try:
        if a.list_modules:
            print('\n'.join(available_modules()))
            return 0
        result = compose(a.module, a.core, a.effort, a.max_chars)
        output = json.dumps(result, ensure_ascii=False, indent=2) + '\n' if a.json else result['text']
        # Redirected Windows stdout may use a legacy code page. Emit the
        # same UTF-8 bytes as the distributed prompt, including LF endings.
        if not sys.stdout.isatty() and hasattr(sys.stdout, 'buffer'):
            sys.stdout.buffer.write(output.encode('utf-8'))
        else:
            sys.stdout.write(output)
        return 0
    except (OSError, ValueError) as e:
        print(str(e), file=sys.stderr)
        return 2
