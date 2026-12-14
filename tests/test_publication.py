"""Protect the public archive boundary and byte-integrity checks."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import package_release as release
from release_check import local_link_error, run_checks


class PublicationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / 'source'
        self.root.mkdir()
        (self.root / 'VERSION').write_text('1.2.3\n', encoding='utf-8')
        (self.root / 'README.md').write_text('# Example\n', encoding='utf-8')
        (self.root / 'docs').mkdir()
        (self.root / 'docs/guide.md').write_text('Public guide\n', encoding='utf-8')

    def test_archive_is_repeatable_and_excludes_local_runtime_data(self):
        for relative in ('docs/.env', 'data/reviews/note.txt', 'data/private.json',
                         'scripts/__pycache__/local.pyc', 'data/cache.sqlite3',
                         'local-evidence/private.txt', '.git/config',
                         'docs/private/note.txt', 'docs/SeCrEtS/note.txt',
                         'data/credentials/account.json', 'data/discovery-state.json',
                         'examples/quality-review.json', 'examples/slopward-run.json',
                         'examples/slopward.release.json'):
            target = self.root / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text('DO NOT DISTRIBUTE', encoding='utf-8')
        release.refresh_manifest(self.root)
        first = release.build_archive(self.root, Path(self.temp.name) / 'first')
        second = release.build_archive(self.root, Path(self.temp.name) / 'second')
        self.assertEqual(first['sha256'], second['sha256'])
        with zipfile.ZipFile(first['archive']) as archive:
            self.assertEqual(set(archive.namelist()), {
                'slopward/VERSION', 'slopward/README.md', 'slopward/docs/guide.md',
                'slopward/MANIFEST.json',
            })
            self.assertIsNone(archive.testzip())
        checksum = Path(first['checksum_file']).read_text(encoding='ascii')
        self.assertEqual(checksum, first['sha256'] + '  slopward-1.2.3.zip\n')

    def test_only_the_frozen_pilot_mappings_are_publishable(self):
        mappings = set(release.PUBLIC_PILOT_MAPPINGS)
        private = 'slopbench/new-trial/mapping.private.json'
        for relative in mappings | {private}:
            target = self.root / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text('{}\n', encoding='utf-8')
        files = release.collect_public_files(self.root)
        self.assertTrue(mappings <= files.keys())
        self.assertNotIn(private, files)

    def test_changed_source_cannot_be_packaged(self):
        release.refresh_manifest(self.root)
        (self.root / 'README.md').write_text('Changed after review', encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'hash mismatch'):
            release.build_archive(self.root, Path(self.temp.name) / 'output')

    def test_new_source_is_not_silently_omitted(self):
        release.refresh_manifest(self.root)
        (self.root / 'docs/new.md').write_text('New', encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'membership is stale'):
            release.verified_snapshot(self.root)

    def test_manifest_cannot_add_private_or_parent_paths(self):
        release.refresh_manifest(self.root)
        manifest_path = self.root / 'MANIFEST.json'
        manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
        manifest['files']['../outside.txt'] = hashlib.sha256(b'private').hexdigest()
        manifest_path.write_text(json.dumps(manifest), encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'membership is stale'):
            release.verified_snapshot(self.root)

    def test_public_symlink_is_rejected_when_supported(self):
        target = self.root / 'docs/linked.md'
        try:
            target.symlink_to(self.root / 'README.md')
        except (OSError, NotImplementedError) as exc:
            self.skipTest(f'Symlink creation unavailable: {exc}')
        with self.assertRaisesRegex(ValueError, 'Symlink'):
            release.refresh_manifest(self.root)

    def test_output_cannot_overwrite_source_tree(self):
        release.refresh_manifest(self.root)
        for destination in (self.root, self.root / 'docs/output'):
            with self.subTest(destination=destination), self.assertRaises(ValueError):
                release.build_archive(self.root, destination)

    def test_local_links_cannot_escape_and_template_resolves_at_root(self):
        self.assertIsNone(local_link_error(self.root, 'docs/README.template.md', 'docs/guide.md'))
        self.assertIn('escapes', local_link_error(self.root, 'README.md', '../outside.txt'))
        self.assertIn('missing', local_link_error(self.root, 'README.md', 'docs/missing.md'))

    def test_local_links_canonicalize_root_before_checking_containment(self):
        root = self.root / 'docs' / '..'
        self.assertIsNone(local_link_error(root, 'README.md', 'docs/guide.md'))
        self.assertIn('escapes', local_link_error(root, 'README.md', '../outside.txt'))

    def test_local_links_must_exist_inside_the_published_archive(self):
        excluded = self.root / 'docs/private/note.txt'
        excluded.parent.mkdir(parents=True)
        excluded.write_text('Local-only material', encoding='utf-8')
        files = release.collect_public_files(self.root)
        self.assertIn('not included', local_link_error(
            self.root, 'README.md', 'docs/private/note.txt', files))
        self.assertIn('not included', local_link_error(
            self.root, 'README.md', 'docs/private/', files))
        self.assertIsNone(local_link_error(self.root, 'README.md', 'docs/guide.md', files))
        self.assertIsNone(local_link_error(self.root, 'README.md', 'docs/', files))

    def test_invalid_manifest_does_not_report_unperformed_scans_as_passed(self):
        report = run_checks(self.root)
        self.assertEqual(report['status'], 'BLOCKED')
        self.assertEqual(len(report['not_run']), 2)
        self.assertFalse(any(check.startswith(('Inspected ', 'Scanned '))
                             for check in report['checks']))


if __name__ == '__main__':
    unittest.main()
