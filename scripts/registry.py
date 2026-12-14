#!/usr/bin/env python3
"""Durable, public-only discovery registry. Never execute upstream code."""
import argparse
import base64
import csv
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import sys
import time
from collections import Counter
from discover import (ROOT, START, Client, Paused, RequestError, atomic_json,
                      initial_tasks, process, valid_name, add_candidate, load_json)
from catalog import seed_records

UTC = dt.timezone.utc

def now():
    return dt.datetime.now(UTC).isoformat(timespec='seconds')

def packed(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(',', ':'))

def digest(obj):
    return hashlib.sha256(packed(obj).encode()).hexdigest()

class Registry:
    def __init__(self, path):
        path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(path, timeout=15)
        self.db.row_factory = sqlite3.Row
        self.db.execute('PRAGMA journal_mode=WAL')
        self.db.execute('PRAGMA foreign_keys=ON')
        self.db.executescript('''
          CREATE TABLE IF NOT EXISTS runs(id INTEGER PRIMARY KEY, signature TEXT NOT NULL,
             profile TEXT NOT NULL, code INTEGER NOT NULL, mode TEXT NOT NULL,
             started TEXT NOT NULL, finished TEXT, since TEXT);
          CREATE TABLE IF NOT EXISTS tasks(id INTEGER PRIMARY KEY, run INTEGER NOT NULL REFERENCES runs(id),
             key TEXT NOT NULL, priority INTEGER NOT NULL, body TEXT NOT NULL,
             state TEXT NOT NULL DEFAULT 'pending', event TEXT, UNIQUE(run,key));
          CREATE INDEX IF NOT EXISTS queue ON tasks(run,state,priority,id);
          CREATE TABLE IF NOT EXISTS repos(key TEXT PRIMARY KEY, github_id TEXT UNIQUE, body TEXT NOT NULL);
          CREATE TABLE IF NOT EXISTS aliases(key TEXT PRIMARY KEY, canonical TEXT NOT NULL REFERENCES repos(key) ON UPDATE CASCADE);
          CREATE TABLE IF NOT EXISTS imports(digest TEXT PRIMARY KEY, imported TEXT NOT NULL);
        ''')
        self.db.commit()

    def close(self):
        self.db.execute('PRAGMA wal_checkpoint(TRUNCATE)'); self.db.close()

    def merge(self, item):
        # No candidate may be admitted if an API result identifies it as private.
        name=item.get('repo','')
        if not valid_name(name) or item.get('private') is True: return
        key=name.lower(); gid=str(item['id']) if item.get('id') is not None else None
        row=self.db.execute('SELECT canonical FROM aliases WHERE key=?',(key,)).fetchone()
        canonical=row['canonical'] if row else key
        old=self.db.execute('SELECT * FROM repos WHERE key=?',(canonical,)).fetchone()
        same=self.db.execute('SELECT * FROM repos WHERE github_id=?',(gid,)).fetchone() if gid else None
        # A confirmed stable ID wins over a spelling or an unverified link. If a
        # name is reused by another ID, retain both historical observations.
        if old and gid and old['github_id'] and gid!=old['github_id']:
            canonical=key+'#'+gid; old=self.db.execute('SELECT * FROM repos WHERE key=?',(canonical,)).fetchone()
        if same:
            if old and old['key']!=same['key'] and old['github_id'] is None:
                prior=json.loads(old['body']); item={**prior,**item,'sources':sorted(set(prior.get('sources',[])+item.get('sources',[])))}
                self.db.execute('UPDATE aliases SET canonical=? WHERE canonical=?',(same['key'],old['key']))
                self.db.execute('DELETE FROM repos WHERE key=?',(old['key'],))
            canonical=same['key']; old=same
        previous=json.loads(old['body']) if old else {}
        aliases=set(previous.get('aliases',[])) | set(item.get('aliases',[])) | {name}
        if previous.get('repo'): aliases.add(previous['repo'])
        merged={**previous,**item}
        # An unverified URL cannot overwrite the display name of confirmed metadata.
        if previous.get('public_metadata_seen') and not item.get('public_metadata_seen'):
            for k in ('repo','url','public_metadata_seen'):
                if k in previous: merged[k]=previous[k]
        merged['sources']=sorted(set(previous.get('sources',[])+item.get('sources',[])))
        merged['aliases']=sorted(aliases,key=str.lower)
        merged['first_seen']=previous.get('first_seen',item.get('observed_at',now()))
        merged['last_seen']=item.get('observed_at',now())
        if gid: merged['id']=gid
        real_id=gid or (old['github_id'] if old else None)
        self.db.execute('INSERT INTO repos(key,github_id,body) VALUES(?,?,?) ON CONFLICT(key) DO UPDATE SET github_id=excluded.github_id,body=excluded.body',(canonical,real_id,packed(merged)))
        self.db.execute('INSERT INTO aliases(key,canonical) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET canonical=excluded.canonical',(key,canonical))

    def import_snapshot(self, path):
        raw=Path(path).read_bytes(); marker=hashlib.sha256(raw).hexdigest()
        if self.db.execute('SELECT 1 FROM imports WHERE digest=?',(marker,)).fetchone(): return 0
        hits=0
        with self.db:
            for line in raw.decode().splitlines():
                query,names=line.split('\t',1)
                for name in names.split():
                    self.merge({'repo':name,'url':'https://github.com/'+name,'status':'unreviewed','sources':['connector:'+query], 'observed_at':'2026-12-12','public_visibility_observed':True});hits+=1
            self.db.execute('INSERT INTO imports VALUES(?,?)',(marker,now()))
        return hits

    def add_tasks(self, run, tasks, priority=10):
        self.db.executemany('INSERT OR IGNORE INTO tasks(run,key,priority,body) VALUES(?,?,?,?)',[(run,digest(t),priority,packed(t)) for t in tasks])

    def start(self, matrix, profile, include_code, mode='auto', today=None):
        today=today or dt.datetime.now(UTC).date()
        sig=digest({'matrix':matrix,'profile':profile,'code':include_code})
        last=self.db.execute('SELECT * FROM runs WHERE signature=? ORDER BY id DESC LIMIT 1',(sig,)).fetchone()
        if last and last['finished'] is None:
            return last['id']
        last_full=self.db.execute("SELECT * FROM runs WHERE signature=? AND mode='full' AND finished IS NOT NULL ORDER BY id DESC LIMIT 1",(sig,)).fetchone()
        if mode=='auto':
            mode='full' if not last_full or (today-dt.date.fromisoformat(last_full['started'][:10])).days>=30 else 'incremental'
        if mode=='incremental' and not last: mode='full'
        since=(dt.date.fromisoformat(last['started'][:10])-dt.timedelta(days=2)).isoformat() if mode=='incremental' else None
        with self.db:
            run=self.db.execute('INSERT INTO runs(signature,profile,code,mode,started,since) VALUES(?,?,?,?,?,?)',(sig,profile,int(include_code),mode,today.isoformat(),since)).lastrowid
            tasks=initial_tasks(matrix,profile,include_code and mode=='full',today)
            for task in tasks:
                if since and task['type']=='search' and task['endpoint']=='repositories':
                    # Search by recent pushes while retaining the full creation-date range.
                    task['q']+=f' pushed:>={since}'
                pr=0 if task['type']=='index' else (20 if task.get('endpoint')=='code' else 10)
                self.add_tasks(run,[task],pr)
            # Requeue previously incomplete partitions from the same matrix. A retry
            # starts at page one so a changed result set cannot skip an earlier page.
            if last and mode=='incremental':
                for row in self.db.execute("SELECT body FROM tasks WHERE run=? AND state IN ('failed','partial')",(last['id'],)):
                    task=json.loads(row['body']);task['page']=1 if task['type']=='search' else task.get('page',1)
                    self.add_tasks(run,[task],5)
        return run

    def pending(self,run):
        return self.db.execute("SELECT * FROM tasks WHERE run=? AND state='pending' ORDER BY priority,id LIMIT 1",(run,)).fetchone()

    def commit_task(self,row,children,event,items):
        with self.db:
            for item in items: self.merge(item)
            self.add_tasks(row['run'],children,row['priority'])
            self.db.execute('UPDATE tasks SET state=?,event=? WHERE id=?',(event['status'],packed(event),row['id']))

    def run(self,run,client,max_seconds=3000):
        deadline=time.monotonic()+max_seconds;reason='queue exhausted';processed=0
        try:
            while (row:=self.pending(run)) is not None:
                if time.monotonic()>=deadline: raise Paused('time budget reached')
                task=json.loads(row['body']);items={}
                try:
                    children,events=process(task,client,items)
                    event=events[0]
                except RequestError as e:
                    children=[];event={'status':'failed','error':str(e),'task':task}
                self.commit_task(row,children,event,items.values());processed+=1
                if processed%25==0: print(f'processed={processed} calls={client.calls}',flush=True)
        except (Paused,KeyboardInterrupt) as e:
            reason=str(e) or 'interrupted'
        if not self.pending(run):
            with self.db: self.db.execute('UPDATE runs SET finished=? WHERE id=?',(now(),run))
        return reason

    def candidates(self):
        seeds={r['repo'].lower() for r in seed_records()}
        result=[]
        for row in self.db.execute('SELECT body FROM repos ORDER BY key'):
            r=json.loads(row['body']);r['in_seed']=any(a.lower() in seeds for a in r.get('aliases',[r['repo']]))
            r['triage_priority']=priority(r)
            result.append(r)
        return sorted(result,key=lambda r:(-r['triage_priority'],r['repo'].lower()))

    def export(self,out,run=None,reason='snapshot'):
        out=Path(out);out.mkdir(parents=True,exist_ok=True);rows=self.candidates()
        atomic_json(out/'candidates.json',rows)
        meta=dict(self.db.execute('SELECT * FROM runs WHERE id=?',(run,)).fetchone()) if run else None
        events=[];states={}
        if run:
            events=[json.loads(r['event']) for r in self.db.execute('SELECT event FROM tasks WHERE run=? AND event IS NOT NULL ORDER BY id',(run,))]
            states={r['state']:r['n'] for r in self.db.execute('SELECT state,count(*) n FROM tasks WHERE run=? GROUP BY state',(run,))}
        status='snapshot_only' if not run else 'paused' if states.get('pending') else 'finished_with_gaps' if states.get('failed') or states.get('partial') else 'finished_within_search_scope'
        report={'status':status,'reason':reason,'run':meta,'task_states':states,'candidate_count':len(rows),'new_vs_seed':sum(not r['in_seed'] for r in rows),'public_rest_metadata_count':sum(bool(r.get('public_metadata_seen')) for r in rows),'source_observations':sum(len(r['sources']) for r in rows),'historical_gap_tasks':self.db.execute("SELECT count(*) FROM tasks WHERE state IN ('failed','partial')").fetchone()[0],'events':events,'limitations':['Finite indexed public search scope only; no completeness guarantee.','Connector and README leads are not audited or endorsed.','Incremental search is push-based; full reconciliation is scheduled every 30 days.','Legacy code search is capped and only attempted during full scans; unresolved gaps remain visible.']}
        atomic_json(out/'discovery-report.json',report)
        return report

def priority(r):
    """Review-order heuristic only. Never an efficacy or trust score."""
    name=r['repo'].lower();s=r.get('sources',[])
    direct=any(x in name for x in ('slop','humanizer','humanize','design-taste','taste-skill'))
    n= min(15,len(set(s))*3)+ (12 if direct else 0)+ (5 if r.get('public_metadata_seen') else 0)
    if r.get('archived'): n-=4
    if r.get('fork'): n-=2
    return max(0,n)

def import_all(reg):
    for path in sorted((ROOT/'data/imports').glob('*.tsv')): reg.import_snapshot(path)
    # Existing live output can be brought over explicitly with --import-json.

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--profile',choices=('core','full'),default='core')
    p.add_argument('--include-code',action='store_true')
    p.add_argument('--mode',choices=('auto','full','incremental'),default='auto')
    p.add_argument('--max-requests',type=int,default=150)
    p.add_argument('--max-seconds',type=int,default=2400)
    p.add_argument('--output',type=Path,default=ROOT/'discovery-output')
    p.add_argument('--import-json',type=Path,help='merge legacy public candidates')
    p.add_argument('--snapshot-only',action='store_true',help='import bundled observations and export; no network')
    a=p.parse_args(argv)
    if min(a.max_requests,a.max_seconds)<1:p.error('budgets must be positive')
    token=os.environ.get('GH_TOKEN') or os.environ.get('GITHUB_TOKEN','')
    if a.include_code and not token and not a.snapshot_only:p.error('code search requires GH_TOKEN or GITHUB_TOKEN')
    reg=Registry(a.output/'registry.sqlite3')
    try:
        import_all(reg)
        if a.import_json:
            with reg.db:
                for r in load_json(a.import_json,[]):
                    # Only import entries already verified public or explicitly source-only.
                    if r.get('private') is True:continue
                    reg.merge(r)
        run=None;reason='bundled connector search snapshot; no REST crawl in this command'
        if not a.snapshot_only:
            matrix=load_json(ROOT/'data/queries.json',{})
            run=reg.start(matrix,a.profile,a.include_code,a.mode)
            client=Client(token,a.max_requests);reason=reg.run(run,client,a.max_seconds)
        report=reg.export(a.output,run,reason)
        print(json.dumps({k:v for k,v in report.items() if k!='events'},indent=2))
        return 2 if report['status']=='paused' else 1 if report['status']=='finished_with_gaps' else 0
    finally: reg.close()

if __name__=='__main__':sys.exit(main())
