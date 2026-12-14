"""Regression tests for the public, prompt-first, domain-neutral release."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from engine import config, run


class UniversalTests(unittest.TestCase):
    def test_prompt_cli_matches_file(self):
        expected = (ROOT / 'SLOPWARD.txt').read_text(encoding='utf-8')
        result = subprocess.run([sys.executable, str(ROOT / 'slopward.py'), 'prompt'], capture_output=True, text=True, encoding='utf-8', check=True, timeout=10)
        self.assertEqual(result.stdout, expected)

    def test_redirected_prompt_preserves_utf8_bytes_with_legacy_codepage(self):
        env = dict(os.environ, PYTHONIOENCODING='cp1252')
        result = subprocess.run([sys.executable, str(ROOT / 'slopward.py'), 'prompt'],
                                capture_output=True, env=env, check=True, timeout=10)
        self.assertEqual(result.stdout, (ROOT / 'SLOPWARD.txt').read_bytes())

    def test_general_profile_names(self):
        names = {p.stem for p in (ROOT / 'profiles').glob('*.json')}
        self.assertEqual(names, {'universal','writing','code','web-ui','research','documents-slides','image','animation','audio','agent-workflow','asset-media','evidence-media'})
        for name in names:
            p = ROOT / 'profiles' / (name + '.json')
            self.assertEqual(json.loads(p.read_text())['profile'], name)

    def test_aspect_is_project_specific(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d) / 'project'
            shutil.copytree(ROOT / 'examples/benchmarks/evidence-clean', root)
            p = root / 'scene.json'
            cfg = config(root, root / 'slopward.project.json')
            original = json.loads(p.read_text())
            for w,h in [(160,90),(90,160),(100,100),(200,85)]:
                with self.subTest(width=w,height=h):
                    m = {**original,'width':w,'height':h}
                    p.write_text(json.dumps(m),encoding='utf-8')
                    self.assertFalse(run(root,cfg)['blockers'])
            m = {**original,'width':160,'height':90,'expected_aspect':[16,9]}
            p.write_text(json.dumps(m),encoding='utf-8')
            self.assertFalse(run(root,cfg)['blockers'])
            m['expected_aspect']=[9,16]
            p.write_text(json.dumps(m),encoding='utf-8')
            r=run(root,cfg)
            self.assertEqual(r['status'],'BLOCKED')
            self.assertIn('wrong-aspect',{f['code'] for x in r['results'] for f in x['findings']})
            m['expected_aspect']=[0,16]
            p.write_text(json.dumps(m),encoding='utf-8')
            self.assertEqual(run(root,cfg)['status'],'BLOCKED')


if __name__ == '__main__': unittest.main()
