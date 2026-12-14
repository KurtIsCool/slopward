"""Small local Python API. Import from an extracted Slopward directory.

No provider calls, network access, installation or artifact edits on import.
"""
from pathlib import Path
import sys

_ROOT = Path(__file__).resolve().parent
if str(_ROOT / 'scripts') not in sys.path:
    sys.path.insert(0, str(_ROOT / 'scripts'))


def build_prompt(modules=None, compact=False, effort='adaptive', max_chars=24000):
    from context import compose
    return compose(modules, compact, effort, max_chars)


def list_modules():
    from context import available_modules
    return available_modules()


def plan_project(root, config_path='slopward.project.json'):
    from engine import config, plan
    base = Path(root).resolve()
    return plan(base, config(base, base / config_path))


def check_project(root, config_path='slopward.project.json', jobs=4):
    """Run built-in checks with no persistent cache; never approve a release."""
    from engine import config, run
    base = Path(root).resolve()
    return run(base, config(base, base / config_path), cache=None, jobs=jobs)
