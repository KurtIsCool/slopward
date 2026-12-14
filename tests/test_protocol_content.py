"""Validate reusable guidance data and its cross-file contracts, not model efficacy."""
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


def read_json(relative):
    return json.loads((ROOT / relative).read_text(encoding='utf-8'))


class ProtocolContentTests(unittest.TestCase):
    def test_module_manifest_is_self_contained_and_unique(self):
        manifest = read_json('modules/index.json')
        self.assertEqual(manifest['schema'], 1)
        seen = set()
        paths = set()
        for module in manifest['modules']:
            with self.subTest(module=module['id']):
                self.assertNotIn(module['id'], seen)
                seen.add(module['id'])
                p = (ROOT / module['path']).resolve()
                self.assertTrue(p.is_relative_to((ROOT / 'modules').resolve()))
                self.assertEqual(p.suffix, '.md')
                self.assertTrue(p.is_file())
                self.assertNotIn(p, paths)
                paths.add(p)
                self.assertTrue(module['title'].strip())
                self.assertTrue(module['when'])
                self.assertTrue(all(isinstance(x, str) and x.strip() for x in module['when']))
        self.assertEqual(paths, set((ROOT / 'modules').glob('*.md')))

    def test_taxonomy_has_context_counterexamples_and_bounded_evidence(self):
        allowed = {'universal'} | {x['id'] for x in read_json('modules/index.json')['modules']}
        taxonomy = read_json('knowledge/taxonomy.json')
        self.assertEqual(taxonomy['schema'], 1)
        seen = set()
        for defect in taxonomy['defects']:
            with self.subTest(defect=defect['id']):
                self.assertNotIn(defect['id'], seen)
                seen.add(defect['id'])
                self.assertIn(defect['severity'], {'low', 'medium', 'high', 'critical'})
                self.assertTrue(defect['contexts'])
                self.assertTrue(set(defect['contexts']) <= allowed)
                for key in ('category', 'trigger', 'repair'):
                    self.assertTrue(defect[key].strip())
                positive, negative = defect['positive_example'], defect['negative_counterexample']
                for example in (positive, negative):
                    for key in ('brief', 'draft', 'why'):
                        self.assertTrue(example[key].strip())
                self.assertNotEqual((positive['brief'], positive['draft']),
                                    (negative['brief'], negative['draft']))
                for key in ('method', 'proof_limit'):
                    self.assertTrue(defect['verification'][key].strip())

    def test_examples_reference_real_defects_and_preserve_clean_controls(self):
        taxonomy_ids = {x['id'] for x in read_json('knowledge/taxonomy.json')['defects']}
        domains = {x['id'] for x in read_json('modules/index.json')['modules']}
        examples = read_json('examples/before-after/cases.json')
        seen = set()
        controls = []
        for case in examples['cases']:
            with self.subTest(case=case['id']):
                self.assertNotIn(case['id'], seen)
                seen.add(case['id'])
                self.assertTrue(set(case['domains']) <= domains)
                self.assertTrue(case['defects'])
                self.assertTrue(set(case['defects']) <= taxonomy_ids)
                self.assertTrue(case['checks'])
                self.assertTrue(all(isinstance(x, str) and x.strip() for x in case['checks']))
                for field in ('brief', 'input', 'before', 'after', 'why'):
                    self.assertTrue(case[field].strip())
                if case['preserve_original']:
                    controls.append(case)
                    self.assertEqual(case['before'], case['after'])
                else:
                    self.assertNotEqual(case['before'], case['after'])
        self.assertTrue(controls, 'A preservation regression suite needs already-good cases.')
        self.assertTrue(any('translation' in c['domains'] for c in controls))
        self.assertTrue(any('writing' in c['domains'] for c in controls))

    def test_craft_patterns_have_context_and_checks(self):
        domains = {x['id'] for x in read_json('modules/index.json')['modules']}
        patterns = read_json('knowledge/craft-patterns.json')['patterns']
        ids = [x['id'] for x in patterns]
        self.assertEqual(len(ids), len(set(ids)))
        for pattern in patterns:
            with self.subTest(pattern=pattern['id']):
                self.assertTrue(set(pattern['domains']) <= domains)
                for key in ('use_when', 'move', 'avoid', 'verification'):
                    self.assertTrue(pattern[key].strip())
                self.assertNotEqual(pattern['example']['before'], pattern['example']['after'])

    def test_effort_modes_are_descriptive_and_have_stop_rules(self):
        effort = read_json('core/effort.json')
        self.assertEqual(effort['kind'], 'descriptive-guidance')
        self.assertEqual({m['id'] for m in effort['modes']}, {'light', 'standard', 'deep'})
        self.assertTrue(effort['stopping_rule'].strip())
        for mode in effort['modes']:
            for key in ('when', 'actions', 'avoid'):
                self.assertTrue(mode[key])

    def test_standalone_copies_and_context_budget(self):
        text = (ROOT / 'SLOPWARD.txt').read_text(encoding='utf-8')
        self.assertEqual(text, (ROOT / 'SLOPWARD.md').read_text(encoding='utf-8'))
        core = (ROOT / 'core/protocol.md').read_text(encoding='utf-8')
        self.assertLessEqual(len(text.split()), 700)
        self.assertLessEqual(len(core.split()), 350)
        for content in (text, core):
            self.assertNotIn('Minecraft Studio', content)
            self.assertNotIn('Pixel Science Studio', content)


if __name__ == '__main__':
    unittest.main()
