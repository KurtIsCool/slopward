import copy
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import wave
import zipfile
import struct,zlib
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from catalog import ROOT
from adapters import ADAPTERS,strict_json
from engine import config,plan,run,compile_context,execute,coverage_report
from registry import digest
from ops import release_init,release_record,release_check,repair_proposal,verify_report
from lab import local_lab, imported_lab
from qualification import Qualification,expand_links
from quality import sha
from routing import route
from journal import journal,dashboard
from sandbox import command,run_sandbox,bounded_process
from discover import Paused

class PlatformTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name);self.cfg={'schema':1,'profile':'writing','artifacts':['draft.txt'],'dependencies':['guide.txt'],'require_final_newline':True};self.write('draft.txt','A finished text.\n');self.write('guide.txt','Style: concise.\n');self.write('review.txt','Independent review fixture.\n')
    def tearDown(self):self.temp.cleanup()
    def write(self,path,text):
        p=self.root/path;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(text,encoding='utf-8');return p
    def loaded(self,cfg=None):return config(self.root,self.write('slopward.project.json',json.dumps(self.cfg if cfg is None else cfg)))
    def report(self,cfg=None,cache=None):return run(self.root,self.loaded(cfg),cache=cache,jobs=2)
    def test_router_tasks(self):self.assertEqual([x['adapter'] for x in plan(self.root,self.loaded())['tasks']],['plain-text','text-hints'])
    def test_cache_hit(self):
        c=self.root/'c.sqlite';a=self.report(cache=c);b=self.report(cache=c);self.assertEqual(a['executed'],2);self.assertEqual(b['cache_hits'],2)
    def test_changed_dependency(self):
        c=self.root/'c.sqlite';self.report(cache=c);self.write('guide.txt','Different');self.assertEqual(self.report(cache=c)['executed'],2)
    def test_selective_invalidation(self):
        cfg=copy.deepcopy(self.cfg);cfg['artifacts'].append('other.txt');self.write('other.txt','Other.\n');c=self.root/'c.sqlite';self.report(cfg,c);self.write('draft.txt','changed\n');r=self.report(cfg,c);self.assertEqual((r['executed'],r['cache_hits']),(2,2))
    def test_no_cache_failed_unavailable(self):
        self.write('draft.txt','bad\n');(self.root/'draft.txt').write_bytes(b'\xff');c=self.root/'c.sqlite';a=self.report(cache=c);b=self.report(cache=c);self.assertEqual(a['status'],'BLOCKED');self.assertEqual(b['executed'],2)
    def test_advisory_not_blocking(self):
        self.write('draft.txt','A historical note saying TODO.\n');r=self.report();self.assertFalse(r['blockers']);self.assertTrue(any(x['status']=='REVIEW' for x in r['results']))
    def test_newline_blocked(self):self.write('draft.txt','no newline');self.assertEqual(self.report()['status'],'BLOCKED')
    def test_python_not_executed(self):
        self.write('script.py','raise RuntimeError("do not run")\n');cfg={'schema':1,'profile':'code','artifacts':['script.py']};self.assertFalse(self.report(cfg)['blockers'])
    def test_duplicate_json(self):
        with self.assertRaises(ValueError):strict_json('{"a":1,"a":2}')
    def test_path_traversal(self):
        cfg=copy.deepcopy(self.cfg);cfg['artifacts']=['../outside']
        with self.assertRaises(ValueError):self.loaded(cfg)
    def test_duplicate_inputs(self):
        cfg=copy.deepcopy(self.cfg);cfg['dependencies'].append('draft.txt')
        with self.assertRaises(ValueError):self.loaded(cfg)
    def test_final_media_requires_video(self):
        cfg=copy.deepcopy(self.cfg);cfg.update(profile='asset-media',media_manifest='draft.txt')
        with self.assertRaises(ValueError):self.loaded(cfg)
    def test_context_conflicts(self):
        cfg=copy.deepcopy(self.cfg);cfg['constraints']={'tone':'plain'};cfg['instructions']=['Keep the approved style.','Keep  the approved style.'];cfg['optional_rules']=[dict(id='a',key='tone',value='ornate',text='Add florid phrases',profiles=['writing']),dict(id='b',key='camera',value='fixed',text='Fixed camera',profiles=['animation']),dict(id='c',key='pacing',value='fast',text='Short sentences',profiles=['writing']),dict(id='d',key='pacing',value='slow',text='Long sentences',profiles=['writing']),dict(id='e',key='units',value='si',text='Use SI units.',profiles=['writing'])]
        x=compile_context(self.loaded(cfg));self.assertEqual(x['selected_optional_rules'],['e']);self.assertEqual(len(x['excluded']),5);self.assertNotIn('florid',x['context']);self.assertIn('Keep the approved style.',x['context'])
    def test_context_budget(self):
        with self.assertRaises(ValueError):compile_context(self.loaded(),budget=200)
    def test_release_init_blocked(self):
        self.write('draft.txt','broken');cfg=self.loaded();r=run(self.root,cfg)
        with self.assertRaises(ValueError):release_init(self.root,cfg,r)
    def test_release_complete(self):
        cfg=self.loaded();r=run(self.root,cfg);m=release_init(self.root,cfg,r)
        for g in m['review']['gates']:m=release_record(self.root,cfg,r,m,g['id'],'PASS','fixture reviewer','fixture review',['review.txt'])
        self.assertEqual(release_check(self.root,cfg,r,m)['status'],'RECORDED_RELEASE_GATES_SATISFIED')
    def test_release_wrong_artifacts(self):
        cfg=self.loaded();r=run(self.root,cfg);m=release_init(self.root,cfg,r);m['review']['artifacts']=[]
        with self.assertRaises(ValueError):release_check(self.root,cfg,r,m)
    def test_release_changed_input(self):
        cfg=self.loaded();r=run(self.root,cfg);m=release_init(self.root,cfg,r);self.write('guide.txt','changed')
        with self.assertRaises(ValueError):release_check(self.root,cfg,r,m)
    def test_release_missing_task(self):
        cfg=self.loaded();r=run(self.root,cfg);r['results'].pop()
        with self.assertRaises(ValueError):verify_report(self.root,cfg,r)
    def test_release_unreviewed(self):
        cfg=self.loaded();r=run(self.root,cfg);m=release_init(self.root,cfg,r);self.assertEqual(release_check(self.root,cfg,r,m)['status'],'BLOCKED')
    def test_release_evidence_not_artifact(self):
        cfg=self.loaded();r=run(self.root,cfg);m=release_init(self.root,cfg,r)
        with self.assertRaises(ValueError):release_record(self.root,cfg,r,m,'brief','PASS','reviewer','reason',['draft.txt'])
    def test_release_tampered_run_reexecutes(self):
        self.write('draft.txt','missing newline');cfg=self.loaded();r=run(self.root,cfg);r['blockers']=[];r['status']='CHECKS_COMPLETE_MANUAL_REVIEW_REQUIRED'
        for x in r['results']:x['status']='PASS';x['findings']=[]
        # Even a forged report with internally consistent scope must fail fresh checks.
        r['coverage']=coverage_report(cfg,[x['task'] for x in r['results']],r['results']);r['coverage_digest']=digest(r['coverage'])
        m=release_init(self.root,cfg,r)
        for g in m['review']['gates']:m=release_record(self.root,cfg,r,m,g['id'],'PASS','reviewer','reason',['review.txt'])
        self.assertEqual(release_check(self.root,cfg,r,m)['status'],'BLOCKED')
    def test_preflight_not_release(self):
        cfg=copy.deepcopy(self.cfg);cfg['phase']='preflight';cfg=self.loaded(cfg);r=run(self.root,cfg)
        with self.assertRaises(ValueError):release_init(self.root,cfg,r)
    def test_repair_preserves_original(self):
        self.write('draft.txt','keep bytes');cfg=self.loaded();p=self.root/'fixed.txt';r=repair_proposal(self.root,cfg,'draft.txt',p);self.assertEqual(p.read_bytes(),b'keep bytes\n');self.assertEqual((self.root/'draft.txt').read_bytes(),b'keep bytes');self.assertEqual(r['status'],'PROPOSED_NOT_APPLIED')
    def test_repair_cannot_overwrite(self):
        self.write('draft.txt','keep bytes');cfg=self.loaded()
        with self.assertRaises(ValueError):repair_proposal(self.root,cfg,'draft.txt',self.root/'draft.txt')
    def test_journal_and_dashboard(self):
        self.write('draft.txt','no newline');r=self.report();p=self.root/'journal.sqlite';journal(p,r);self.write('draft.txt','fixed\n');r=self.report();x=journal(p,r);self.assertEqual(len(x['latest_comparison']['resolved_error_instances']),1)
        r['results'][0]['findings']=[dict(code='x',location='',evidence='<script>alert(1)</script>')];out=self.root/'report.html';dashboard(r,out);self.assertIn('&lt;script&gt;',out.read_text());self.assertNotIn('<script>',out.read_text())
    def test_png_crc(self):
        def chunk(t,b):return struct.pack('>I',len(b))+t+b+struct.pack('>I',zlib.crc32(t+b)&0xffffffff)
        raw=b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',1,1,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(b'\x00\x00\x00\x00'))+chunk(b'IEND',b'');p=self.root/'a.png';p.write_bytes(raw);self.assertEqual(ADAPTERS['png-structure'](self.root,'a.png',{}),[]);p.write_bytes(raw[:-1]+b'0');self.assertEqual(ADAPTERS['png-structure'](self.root,'a.png',{})[0]['code'],'png-structure')
    def test_wav_truncated(self):
        p=self.root/'test.wav'
        with wave.open(str(p),'wb') as f:f.setparams((1,2,8000,0,'NONE','not compressed'));f.writeframes(b'\0\0'*80)
        self.assertEqual(ADAPTERS['wav-structure'](self.root,'test.wav',{}),[]);p.write_bytes(p.read_bytes()[:-10]);self.assertEqual(ADAPTERS['wav-structure'](self.root,'test.wav',{})[0]['code'],'wav-structure')
    def test_office_required_part(self):
        p=self.root/'x.docx'
        with zipfile.ZipFile(p,'w') as z:z.writestr('[Content_Types].xml','<Types/>');z.writestr('word/document.xml','<document/>')
        self.assertEqual(ADAPTERS['office-container'](self.root,'x.docx',{}),[])
        with zipfile.ZipFile(p,'w') as z:z.writestr('x','data')
        self.assertEqual(ADAPTERS['office-container'](self.root,'x.docx',{})[0]['code'],'office-container')
    @unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'),'FFmpeg not installed')
    def test_real_final_decode(self):
        p=self.root/'clip.mp4';subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=c=blue:s=90x160:r=10:d=1','-c:v','mpeg4',str(p)],check=True,timeout=15)
        cfg={'schema':1,'profile':'animation','artifacts':['clip.mp4'],'video':{'width':90,'height':160}};r=self.report(cfg);self.assertEqual([x['status'] for x in r['results']],['PASS','PASS']);cfg['video']['width']=160;self.assertEqual(self.report(cfg)['status'],'BLOCKED')


    @unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'),'FFmpeg not installed')
    def test_media_video_matches_manifest(self):
        shutil.copyfile(ROOT/'examples/benchmarks/evidence-clean/scene.json',self.root/'scene.json');shutil.copyfile(ROOT/'examples/benchmarks/evidence-clean/source.txt',self.root/'source.txt')
        subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=c=blue:s=90x160:r=24:d=2','-c:v','mpeg4',str(self.root/'clip.mp4')],check=True,timeout=15)
        cfg={'schema':1,'profile':'evidence-media','artifacts':['clip.mp4'],'dependencies':['scene.json','source.txt'],'media_manifest':'scene.json'}
        self.assertEqual(self.report(cfg)['status'],'CHECKS_COMPLETE_MANUAL_REVIEW_REQUIRED')
        m=json.loads((self.root/'scene.json').read_text());m['fps']=30;self.write('scene.json',json.dumps(m));r=self.report(cfg);self.assertEqual(r['status'],'BLOCKED');self.assertIn('wrong-fps',{f['code'] for x in r['results'] for f in x['findings']})

class LabAndQualification(unittest.TestCase):
    def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.base=Path(self.tmp.name);self.q=Qualification(self.base/'q.sqlite');self.rows=json.loads((ROOT/'data/inspected-upstreams.json').read_text());self.r=self.rows[0]
    def tearDown(self):self.q.close();self.tmp.cleanup()
    def test_corpus(self):
        r=local_lab(ROOT/'examples/benchmarks/corpus.json');self.assertEqual(r['metrics']['cases'],32);self.assertEqual(r['metrics']['false_negatives'],0);self.assertEqual(r['metrics']['false_positives'],2)
    def test_validation_split(self):self.assertGreater(local_lab(ROOT/'examples/benchmarks/corpus.json','validation')['metrics']['cases'],10)
    def test_seeds_only_inspected(self):
        for r in self.rows:self.q.add(r)
        self.assertEqual(len(self.q.rows()),6);self.assertFalse(route(self.q.rows(),'evidence-media',self.base)['selected']);self.assertFalse(self.q.add(self.rows[0]))
    def test_cannot_promote_inspected(self):
        self.q.add(self.r);r={**self.r,'state':'approved'}
        with self.assertRaises((ValueError,AttributeError)):self.q.add(r,self.base)
    def test_rename_single_identity(self):
        self.q.add(self.r);r=copy.deepcopy(self.r);r['repo']='other/renamed';r['evidence'][0]['url']='https://github.com/'+r['repo']+'/blob/'+r['commit']+'/README.md';self.q.add(r);self.assertEqual(len(self.q.rows()),1);self.assertEqual(len(self.q.history(r['github_id'])),2)
    def test_new_revision_needs_inspection(self):
        self.q.add(self.r);r={**self.r,'state':'evaluated','commit':'a'*40}
        with self.assertRaises((ValueError,AttributeError)):self.q.add(r,self.base)
    def test_benchmarked_route_and_stale_evidence(self):
        r=copy.deepcopy(self.r);self.q.add(r)
        # Mock external predictions, not a real upstream evaluation.
        cases=[{'id':str(i),'defects':['issue'] if i<20 else []} for i in range(40)];baseline=[{'id':x['id'],'defects':[]} for x in cases];pred=cases
        for name,value in [('cases',cases),('baseline',baseline),('pred',pred)]: (self.base/name).write_text(json.dumps(value))
        report=imported_lab(self.base/'cases',self.base/'baseline',self.base/'pred',r['repo'],r['commit']);(self.base/'bench').write_text(json.dumps(report));(self.base/'evidence').write_text('Mock human qualification fixture')
        r.update(state='evaluated',benchmark={'status':'MEASURED','report_file':'bench','report_sha256':sha(self.base/'bench'),'corpus_sha256':report['corpus_sha256'],'metrics':report['metrics'],'baseline_comparison':report['baseline_comparison']});self.q.add(r,self.base)
        r.update(state='approved',license_review='PASS',permissions_review='PASS',dependency_review='PASS',source_review='PASS',benchmark_review='PASS',corpus_review='PASS',review_evidence=[{'path':'evidence','sha256':sha(self.base/'evidence')}],role='coding-policy',measured_cost={'context_chars':500,'runtime_ms':100});self.q.add(r,self.base)
        self.assertEqual(len(route(self.q.rows(),'code',self.base)['selected']),1);self.assertEqual(len(route(self.q.rows(),'code',self.base,max_context=100)['selected']),0);(self.base/'bench').write_text('changed');self.assertEqual(len(route(self.q.rows(),'code',self.base)['selected']),0)
    def test_recursive_resume(self):
        class Fake:
            def get(self,path,params=None):
                if path.endswith('/readme'):
                    import base64
                    content='https://github.com/a/second' if '/first/' in path else 'https://github.com/a/first'
                    return {'encoding':'base64','content':base64.b64encode(content.encode()).decode(),'path':'README.md','sha':'b'*40}
                if '/commits/' in path:return {'sha':'a'*40}
                name=path.removeprefix('/repos/');return {'private':False,'id':1 if name.endswith('first') else 2,'full_name':name,'default_branch':'main'}
        a=expand_links(['a/first'],Fake(),self.base/'registry.sqlite',self.base/'state.json',1,2);self.assertEqual(a['status'],'PARTIAL');b=expand_links(['a/first'],Fake(),self.base/'registry.sqlite',self.base/'state.json',3,2);self.assertEqual(b['status'],'FINISHED_SCOPED_LINK_CRAWL');self.assertEqual(b['inspected'],2)

class SandboxTests(unittest.TestCase):
    def test_flags(self):
        cmd=command({'image':'example/tool@sha256:'+'a'*64,'args':['--scan']},Path('/tmp/slopward'), 'slopward-x','docker');self.assertIn('--network',cmd);self.assertIn('none',cmd);self.assertIn('--read-only',cmd);self.assertIn('--cap-drop',cmd);self.assertIn('readonly',','.join(cmd));self.assertNotIn('--privileged',cmd)
    def test_reject_unpinned(self):
        with self.assertRaises(ValueError):command({'image':'example/tool:latest'},Path('/tmp/stage'),'test','docker')
    def test_no_fallback(self):
        with patch('sandbox.shutil.which',return_value=None):self.assertEqual(run_sandbox(Path('.'),{'schema':1,'inputs':['x.txt']},True)['status'],'NOT_TESTED')
    def test_requires_optin(self):
        with self.assertRaises(ValueError):run_sandbox(Path('.'),{},False)
    def test_output_limit(self):
        with self.assertRaises(RuntimeError):bounded_process([sys.executable,'-c','print("x"*10000)'],5,dict(os.environ),limit=256)

if __name__=='__main__':unittest.main()
