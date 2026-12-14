import copy
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from quality import initialize, record, check, scan_text, probe_media, profile, ref
from shortlist import STACKS
from catalog import seed_records
from triage import all_rows, search, inspect

class QualityTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.base=Path(self.temp.name);(self.base/'final.txt').write_text('A finished result.');(self.base/'evidence.txt').write_text('Review fixture: expected behavior checked.');self.m=initialize('universal',['final.txt'],self.base)
    def tearDown(self):self.temp.cleanup()
    def complete(self):
        for g in self.m['gates']:record(self.m,g['id'],'PASS','reviewer','fixture inspection',['evidence.txt'],self.base)
    def test_unreviewed_blocked(self):self.assertEqual(check(self.m,self.base)['status'],'BLOCKED')
    def test_pass_without_evidence_rejected(self):
        with self.assertRaises(ValueError):record(self.m,'brief','PASS','reviewer','verified',[],self.base)
    def test_waiver_rejected(self):
        with self.assertRaises(ValueError):record(self.m,'brief','NA','reviewer','skip',[],self.base)
    def test_all_recorded(self):self.complete();self.assertEqual(check(self.m,self.base)['status'],'RECORDED_GATES_SATISFIED')
    def test_stale_artifact(self):
        self.complete();(self.base/'final.txt').write_text('Changed');self.assertIn('changed file: final.txt',check(self.m,self.base)['problems'])
    def test_stale_evidence(self):
        self.complete();(self.base/'evidence.txt').write_text('Changed');self.assertEqual(check(self.m,self.base)['status'],'BLOCKED')
    def test_missing_gate(self):
        self.complete();self.m['gates'].pop();self.assertEqual(check(self.m,self.base)['status'],'BLOCKED')
    def test_duplicate_gate(self):
        self.complete();self.m['gates'].append(self.m['gates'][0]);self.assertEqual(check(self.m,self.base)['status'],'BLOCKED')
    def test_profile_drift(self):
        self.complete();self.m['profile_sha256']='broken';self.assertEqual(check(self.m,self.base)['status'],'BLOCKED')
    def test_traversal(self):
        with self.assertRaises(ValueError):ref(self.base,'../outside')
    def test_empty_evidence(self):
        (self.base/'empty').touch()
        with self.assertRaises(ValueError):ref(self.base,'empty')
    def test_text_scan_fences(self):
        f=self.base/'draft.md';f.write_text('Here is the revised draft\n```\nTODO\n```\n[NEED: real figures]\n');r=scan_text(f);self.assertEqual([x['line'] for x in r['findings']],[1,5])
    def test_text_clean(self):self.assertEqual(scan_text(self.base/'final.txt')['status'],'NO_MATCHED_HINTS')
    def test_profiles_and_stacks(self):
        seeds={r['repo'].lower() for r in seed_records()}
        for n,tools in STACKS.items():
            gates=profile(n)['gates'];self.assertEqual(len(gates),len({g['id'] for g in gates}));self.assertTrue(all(repo.lower() in seeds for _,repo in tools))
    def test_find_and_dedupe(self):
        rows=all_rows();self.assertGreaterEqual(len(rows),500);self.assertEqual(len(rows),len({r['repo'].lower() for r in rows}));self.assertIn('AThevon/genjutsu',[r['repo'] for r in search('genjutsu',rows=rows)])
    @unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'),'FFmpeg not installed')
    def test_real_video_probe(self):
        f=self.base/'clip.mp4';subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=c=black:s=90x160:r=10:d=1','-f','lavfi','-i','sine=frequency=440:duration=1','-c:v','mpeg4','-c:a','aac','-shortest',str(f)],check=True,timeout=20)
        self.assertEqual(probe_media(f,90,160,True)['status'],'PASS_METADATA_ONLY');self.assertEqual(probe_media(f,160,90,True)['status'],'FAIL')

class InspectTests(unittest.TestCase):
    def test_private_blocked(self):
        class Fake:
            def get(self,*a,**kw):return {'private':True}
        with self.assertRaises(ValueError):inspect('a/b',Fake())
    def test_commit_pinned(self):
        class Fake:
            def get(self,path,params=None):
                if path.endswith('/readme'):
                    assert params=={'ref':'a'*40};return {'encoding':'base64','content':'aGVsbG8=','path':'README.md'}
                if '/commits/' in path:return {'sha':'a'*40}
                return {'private':False,'full_name':'a/b','default_branch':'main'}
        x=inspect('a/b',Fake());self.assertEqual(x['commit'],'a'*40);self.assertIn('/blob/'+'a'*40+'/',x['evidence'][0]['url']);self.assertIn('NOT evaluated',x['review_status'])

if __name__=='__main__':unittest.main()
