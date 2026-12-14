"""Reports must not consume artifacts, proposals or databases as temporary files."""
from contextlib import redirect_stdout, redirect_stderr
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from discover import atomic_json
from platform_cli import main


class WriteSafetyTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
    def tearDown(self):self.tmp.cleanup()
    def invoke(self,args):
        with redirect_stdout(io.StringIO()),redirect_stderr(io.StringIO()):return main(args)
    def project(self,name,content):
        (self.root/name).write_text(content,encoding='utf-8')
        (self.root/'slopward.project.json').write_text(json.dumps({'schema':1,'profile':'writing','artifacts':[name],'require_final_newline':True}))
    def test_existing_predictable_tmp_artifact_survives(self):
        self.project('report.json.tmp','Preserve this input.\n')
        original=(self.root/'report.json.tmp').read_bytes()
        code=self.invoke(['plan','--root',str(self.root),'--output',str(self.root/'report.json')])
        self.assertEqual(code,0)
        self.assertEqual((self.root/'report.json.tmp').read_bytes(),original)
        self.assertTrue((self.root/'report.json').exists())
    def test_serialization_failure_preserves_existing_report(self):
        p=self.root/'report.json';p.write_text('original')
        with self.assertRaises(ValueError):atomic_json(p,{'x':float('nan')})
        self.assertEqual(p.read_text(),'original')
        self.assertEqual(list(self.root.iterdir()),[p])
    def test_repair_cannot_overwrite_its_proposal_with_report(self):
        self.project('draft.txt','Original')
        p=self.root/'proposal.txt'
        code=self.invoke(['repair','draft.txt','--root',str(self.root),'--proposal',str(p),'--output',str(p)])
        self.assertEqual(code,2);self.assertFalse(p.exists())
        self.assertEqual((self.root/'draft.txt').read_text(),'Original')
    def test_run_report_cache_collision_refused_before_write(self):
        self.project('draft.txt','Text\n');p=self.root/'cache.sqlite3'
        code=self.invoke(['run','--root',str(self.root),'--cache',str(p),'--output',str(p)])
        self.assertEqual(code,2);self.assertFalse(p.exists())
    def test_repair_check_keeps_proposal_input(self):
        self.project('draft.txt','Original\n');p=self.root/'proposal.txt';p.write_text('Proposed\n')
        code=self.invoke(['repair-check','draft.txt','--root',str(self.root),'--proposal',str(p),'--output',str(p)])
        self.assertEqual(code,2);self.assertEqual(p.read_text(),'Proposed\n')
    def test_history_and_dashboard_cannot_replace_inputs(self):
        p=self.root/'input.json';p.write_text('unchanged')
        for args in (['history',str(p),'--output',str(p)],['dashboard',str(p),'--html',str(p)]):
            self.assertEqual(self.invoke(args),2)
            self.assertEqual(p.read_text(),'unchanged')


if __name__=='__main__':unittest.main()
