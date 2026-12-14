"""Append-only qualification history, explicit provenance, and bounded recursive link discovery."""
import json
import os
from pathlib import Path
import re
import sqlite3
from catalog import ROOT
from discover import Client, Paused, RequestError, valid_name, atomic_json
from registry import digest, now, Registry
from triage import inspect
from quality import inside, sha

HEX=re.compile(r'[a-f0-9]{40}')
STATES={'candidate','inspected','evaluated','approved','rejected','retired'}
TRANS={'candidate':{'inspected','rejected'},'inspected':{'inspected','evaluated','rejected'},'evaluated':{'evaluated','approved','rejected','inspected'},'approved':{'retired','inspected','rejected'},'rejected':{'inspected','retired'},'retired':{'inspected'}}


def validate_review(r):
    if not valid_name(r.get('repo')) or not str(r.get('github_id','')).isdigit() or r.get('visibility')!='public':raise ValueError('canonical public repository identity required')
    state=r.get('state')
    if state not in STATES:raise ValueError('invalid state')
    if not isinstance(r.get('reviewer'),str) or not r['reviewer'].strip() or not isinstance(r.get('rationale'),str) or not r['rationale'].strip():raise ValueError('reviewer and rationale required')
    if state in ('inspected','evaluated','approved'):
        if not HEX.fullmatch(str(r.get('commit',''))) or not r.get('evidence'):raise ValueError('commit-pinned source evidence required')
        for e in r['evidence']:
            if not HEX.fullmatch(str(e.get('blob_sha',''))) or not e.get('path') or e.get('url')!='https://github.com/'+r['repo']+'/blob/'+r['commit']+'/'+e['path']:raise ValueError('invalid exact source reference')
    if state in ('evaluated','approved'):
        b=r.get('benchmark')
        if not isinstance(b,dict):raise ValueError('measured benchmark evidence required')
        metrics=b.get('metrics',{});recall=metrics.get('recall');fp=metrics.get('clean_case_false_alarm_rate')
        if b.get('status')!='MEASURED' or not re.fullmatch(r'[a-f0-9]{64}',str(b.get('report_sha256',''))) or not re.fullmatch(r'[a-f0-9]{64}',str(b.get('corpus_sha256',''))) or type(recall) not in (int,float) or not 0<=recall<=1 or type(fp) not in (int,float) or not 0<=fp<=1 or not metrics.get('cases'):raise ValueError('measured benchmark evidence required')
        if state=='approved':
            if any(r.get(k)!='PASS' for k in ('license_review','permissions_review','dependency_review','source_review','benchmark_review','corpus_review')):raise ValueError('approval requires source, license, permission, dependency, benchmark and corpus reviews')
            if not r.get('review_evidence') or metrics.get('positive_cases',0)<20 or metrics.get('negative_controls',0)<20 or recall<.95 or fp>.05 or b.get('baseline_comparison')!='IMPROVED':raise ValueError('approval threshold or evidence not met')
    return r


class Qualification:
    def __init__(self,path):
        path=Path(path);path.parent.mkdir(parents=True,exist_ok=True);self.db=sqlite3.connect(path)
        self.db.execute('CREATE TABLE IF NOT EXISTS events (id INTEGER PRIMARY KEY, github_id TEXT NOT NULL, commit_sha TEXT NOT NULL, state TEXT NOT NULL, event_hash TEXT UNIQUE NOT NULL, body TEXT NOT NULL)');self.db.commit()
    def close(self):self.db.close()
    def latest(self,github_id):
        row=self.db.execute('SELECT body FROM events WHERE github_id=? ORDER BY id DESC LIMIT 1',(str(github_id),)).fetchone();return json.loads(row[0]) if row else None
    def add(self,r,base=None):
        r=validate_review(r);gid=str(r['github_id']);event=digest(r)
        if self.db.execute('SELECT 1 FROM events WHERE event_hash=?',(event,)).fetchone():return False
        prev=self.latest(gid);old=prev['state'] if prev else 'candidate';state=r['state']
        if (state=='candidate' and prev) or (state!='candidate' and state not in TRANS[old]):raise ValueError(f'invalid transition {old} -> {state}')
        if state in ('evaluated','approved') and (not prev or prev.get('commit')!=r.get('commit')):raise ValueError('new revision must be inspected first')
        if state in ('evaluated','approved'):
            if base is None:raise ValueError('local benchmark evidence root required')
            b=r['benchmark'];p=inside(base,b['report_file'])
            if sha(p)!=b['report_sha256']:raise ValueError('benchmark report hash mismatch')
            report=json.loads(p.read_text(encoding='utf-8'))
            if report.get('subject')!={'repo':r['repo'],'commit':r['commit']} or report.get('corpus_sha256')!=b['corpus_sha256'] or report.get('metrics')!=b['metrics'] or report.get('baseline_comparison')!=b.get('baseline_comparison'):raise ValueError('benchmark report not bound to this tool revision or metrics')
            if state=='approved':
                for e in r['review_evidence']:
                    if sha(inside(base,e['path']))!=e['sha256']:raise ValueError('changed review evidence')
        with self.db:self.db.execute('INSERT INTO events(github_id,commit_sha,state,event_hash,body) VALUES(?,?,?,?,?)',(gid,r.get('commit',''),state,event,json.dumps(r,sort_keys=True)))
        return True
    def rows(self):return [json.loads(r[0]) for r in self.db.execute('SELECT body FROM events WHERE id IN (SELECT max(id) FROM events GROUP BY github_id) ORDER BY github_id')]
    def history(self,gid):return [json.loads(r[0]) for r in self.db.execute('SELECT body FROM events WHERE github_id=? ORDER BY id',(str(gid),))]


def expand_links(roots,client,registry_path,state_path,max_repos=20,max_depth=2):
    """Explicit breadth-first crawl of pinned README links; resumable, never executes code."""
    if not 1<=max_repos<=200 or not 0<=max_depth<=4 or not roots or any(not valid_name(r) for r in roots):raise ValueError('invalid crawl scope')
    state_path=Path(state_path);signature=digest({'roots':sorted(set(r.lower() for r in roots)),'depth':max_depth})
    state=json.loads(state_path.read_text()) if state_path.exists() else {'signature':signature,'pending':[[r,0] for r in sorted(set(roots),key=str.lower)],'seen':[],'inspected':[],'errors':[]}
    if state['signature']!=signature:raise ValueError('scope changed; use a new state path')
    reg=Registry(registry_path);seen=set(state['seen']);count=0
    try:
        while state['pending'] and count<max_repos:
            name,depth=state['pending'][0];key=name.lower()
            if key in seen:state['pending'].pop(0);continue
            try:
                r=inspect(name,client,False)
                with reg.db:
                    reg.merge({'repo':r['repo'],'id':r['id'],'url':r['url'],'public_metadata_seen':True,'sources':['recursive-inspect:'+r['commit']], 'observed_at':now()})
                    for link in r.get('linked_repository_leads',[]):
                        reg.merge({'repo':link,'url':'https://github.com/'+link,'sources':['pinned-readme:'+r['repo']+'@'+r['commit']], 'status':'unreviewed'})
                        if depth<max_depth and link.lower() not in seen:state['pending'].append([link,depth+1])
                state['inspected'].append({k:r.get(k) for k in ('repo','id','commit','evidence','limitations')})
            except Paused:break
            except (RequestError,ValueError) as e:state['errors'].append({'repo':name,'error':str(e)})
            state['pending'].pop(0);seen.add(key);state['seen']=sorted(seen);count+=1;atomic_json(state_path,state)
        atomic_json(state_path,state);reg.export(Path(registry_path).parent)
        return {'inspected':len(state['inspected']),'errors':state['errors'],'pending':len(state['pending']),'status':'PARTIAL' if state['pending'] or state['errors'] else 'FINISHED_SCOPED_LINK_CRAWL'}
    finally:reg.close()
