import sys
import unittest
from pathlib import Path
import datetime as dt
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from discover import (add_candidate, extract_links, initial_tasks, split_task, process, query_task, rendered_query, report)
from catalog import seed_records

class Fake:
    def __init__(self, payload): self.payload=payload
    def get(self,*args,**kwargs): return self.payload

class DiscoveryTests(unittest.TestCase):
    def task(self): return query_task('"anti-slop" in:name,description,readme',start='2020-01-01',end='2020-01-10')
    def test_seed_unique(self):
        rows=seed_records()
        self.assertEqual(len(rows),len({r['repo'].lower() for r in rows}))
        self.assertGreaterEqual(len(rows),100)
    def test_links(self):
        t='[repo](https://github.com/A-B/c_d/tree/main) https://github.com/a-b/C_D.git https://github.com/topics/ai-slop https://github.com/other/abc.'
        self.assertEqual({n.lower() for n in extract_links(t)}, {'a-b/c_d','other/abc'})
    def test_case_dedupe_and_private(self):
        c={}
        add_candidate(c,'Alice/Repo','one')
        add_candidate(c,'alice/repo','two',{'private':False,'id':123,'fork':True})
        add_candidate(c,'Alice/private','hidden',{'private':True})
        self.assertEqual(len(c),1)
        self.assertEqual(c['alice/repo']['sources'],['one','two'])
        self.assertTrue(c['alice/repo']['public_metadata_seen'])
    def test_date_split(self):
        a,b=split_task(self.task())
        self.assertEqual(a['start'],'2020-01-01'); self.assertEqual(b['end'],'2020-01-10')
        self.assertEqual(dt.date.fromisoformat(a['end'])+dt.timedelta(days=1),dt.date.fromisoformat(b['start']))
    def test_star_split_and_terminal(self):
        t={**self.task(),'end':'2020-01-01','stars_low':0,'stars_high':3}
        a,b=split_task(t); self.assertEqual(a['stars_high']+1,b['stars_low'])
        self.assertEqual(split_task({**t,'stars_high':0}),[])
    def test_public_search(self):
        self.assertIn('is:public fork:true',rendered_query(self.task()))
    def test_overflow_splits(self):
        c={}; tasks,events=process(self.task(),Fake({'total_count':1001,'incomplete_results':False,'items':[]}),c)
        self.assertEqual(len(tasks),2); self.assertEqual(events[0]['status'],'partitioned')
    def test_partial_terminal(self):
        t={**self.task(),'end':'2020-01-01','stars_low':0,'stars_high':0}
        _,events=process(t,Fake({'total_count':3,'incomplete_results':True,'items':[]}),{})
        self.assertEqual(events[0]['status'],'partial')
    def test_page_and_candidate(self):
        c={}; tasks,events=process(self.task(),Fake({'total_count':101,'incomplete_results':False,'items':[{'full_name':'a/b','private':False,'id':1}]}),c)
        self.assertEqual(tasks[0]['page'],2); self.assertIn('a/b',c)
    def test_code_cap(self):
        t=query_task('"anti-slop" filename:SKILL.md','code')
        _,events=process(t,Fake({'total_count':1500,'items':[{'repository':{'full_name':'a/b','private':False}}]}),{})
        self.assertEqual(events[0]['status'],'partial')
    def test_report_never_claims_complete_universe(self):
        s={'pending':[],'events':[{'status':'partial'}],'profile':'core','include_code':False,'initial_tasks':1}
        self.assertEqual(report(s,{},set(),1,'done')['status'],'finished_with_gaps')

if __name__=='__main__': unittest.main()
