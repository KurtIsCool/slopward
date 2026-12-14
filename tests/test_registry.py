import datetime as dt
import json
from pathlib import Path
import sys
import tempfile
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from registry import Registry, import_all
from discover import Paused, RequestError, process, query_task

MATRIX={'repository_queries':[{'profile':'core','group':'keyword','q':'"anti-slop"'}],'code_queries':[],'readme_indexes':[]}
TODAY=dt.date(2026,12,12)

class Client:
    calls=0
    def __init__(self, responses):self.responses=iter(responses);self.calls=0
    def get(self,*args,**kw):
        self.calls+=1;r=next(self.responses)
        if isinstance(r,Exception):raise r
        return r

def row(name,identity):return {'full_name':name,'id':identity,'private':False}
def page(items,count=None,partial=False):return {'items':items,'total_count':len(items) if count is None else count,'incomplete_results':partial}

class RegistryTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.p=Path(self.temp.name);self.reg=Registry(self.p/'db.sqlite3')
    def tearDown(self):self.reg.close();self.temp.cleanup()
    def start(self,day=TODAY,mode='auto'):return self.reg.start(MATRIX,'core',False,mode,day)
    def test_resume_after_budget(self):
        run=self.start();c=Client([page([row('a/b',1)],101),Paused('budget')]);self.reg.run(run,c)
        self.assertEqual(self.reg.export(self.p,run)['status'],'paused');self.reg.close();self.reg=Registry(self.p/'db.sqlite3')
        self.assertEqual(run,self.start());self.reg.run(run,Client([page([row('a/c',2)],101)]))
        self.assertEqual(len(self.reg.candidates()),2);self.assertIsNone(self.reg.pending(run))
    def test_resume_after_network_outage(self):
        run=self.start();self.reg.run(run,Client([Paused('network')]))
        self.assertIsNotNone(self.reg.pending(run));self.assertEqual(self.reg.export(self.p,run)['status'],'paused')
    def test_incremental_and_full_reconciliation(self):
        r=self.start();self.reg.run(r,Client([page([])]));r2=self.start(TODAY+dt.timedelta(days=7))
        self.assertIn('pushed:>=2026-12-10',json.loads(self.reg.pending(r2)['body'])['q'])
        self.reg.run(r2,Client([page([])]));r3=self.start(TODAY+dt.timedelta(days=31));self.assertNotIn('pushed:',json.loads(self.reg.pending(r3)['body'])['q'])
    def test_gap_retry(self):
        r=self.start();self.reg.run(r,Client([RequestError('HTTP 422')]));self.assertEqual(self.reg.export(self.p,r)['status'],'finished_with_gaps')
        r2=self.start(TODAY+dt.timedelta(days=7));self.assertEqual(self.reg.pending(r2)['priority'],5)
    def test_id_merge(self):
        for name in ('oldowner/name','newowner/name'):
            with self.reg.db:self.reg.merge({'repo':name,'id':123,'sources':[name],'public_metadata_seen':True})
        x=self.reg.candidates();self.assertEqual(len(x),1);self.assertEqual(x[0]['repo'],'newowner/name');self.assertEqual(set(x[0]['aliases']),{'oldowner/name','newowner/name'})
    def test_unverified_alias_does_not_replace_canonical(self):
        with self.reg.db:
            self.reg.merge({'repo':'oldowner/name','id':123,'sources':['api'],'public_metadata_seen':True})
            self.reg.merge({'repo':'newowner/name','id':123,'sources':['api'],'public_metadata_seen':True})
            self.reg.merge({'repo':'oldowner/name','sources':['index']})
        self.assertEqual(self.reg.candidates()[0]['repo'],'newowner/name')
    def test_name_reuse(self):
        with self.reg.db:
            self.reg.merge({'repo':'a/b','id':1,'sources':['first']})
            self.reg.merge({'repo':'a/b','id':2,'sources':['second']})
        self.assertEqual(len(self.reg.candidates()),2)
    def test_import_is_idempotent(self):
        f=self.p/'snapshot.tsv';f.write_text('q\ta/b A/B a/c\nq2\ta/b\n');self.assertEqual(self.reg.import_snapshot(f),4);self.assertEqual(self.reg.import_snapshot(f),0)
        self.assertEqual(len(self.reg.candidates()),2);self.assertEqual(len(self.reg.candidates()[0]['sources']),2)
    def test_private_and_invalid_excluded(self):
        with self.reg.db:
            self.reg.merge({'repo':'a/private','private':True});self.reg.merge({'repo':'invalid'})
        self.assertEqual(self.reg.candidates(),[])
    def test_transaction_rolls_back(self):
        r=self.start();task=self.reg.pending(r)
        with self.assertRaises(TypeError):self.reg.commit_task(task,[],{'status':'complete'},[{'repo':'a/b','sources':['x']},{'repo':'a/c','sources':[object()]}])
        self.assertEqual(self.reg.candidates(),[]);self.assertIsNotNone(self.reg.pending(r))
    def test_partition_retains_observed_page(self):
        t=query_task('x',start='2026-01-01',end='2026-02-01');c={}
        children,events=process(t,Client([page([row('a/b',1)],1001)]),c)
        self.assertEqual(len(children),2);self.assertIn('a/b',c);self.assertEqual(events[0]['status'],'partitioned')
    def test_new_matrix_does_not_resume_old(self):
        r=self.start();m={**MATRIX,'repository_queries':[]};r2=self.reg.start(m,'core',False,'auto',TODAY);self.assertNotEqual(r,r2)
    def test_source_snapshot(self):
        import_all(self.reg);c=self.reg.candidates()
        from catalog import ROOT, seed_records
        expected={n.lower() for p in (ROOT/'data/imports').glob('*.tsv') for line in p.read_text().splitlines() for n in line.split('\t',1)[1].split()}
        self.assertEqual({r['repo'].lower() for r in c},expected)
        self.assertEqual(sum(not x['in_seed'] for x in c),len(expected-{r['repo'].lower() for r in seed_records()}))

if __name__=='__main__':unittest.main()
