#!/usr/bin/env python3
"""Discover public GitHub repositories without installing or executing their contents."""
import argparse
import base64
import datetime as dt
import json
import os
import re
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from pathlib import Path
from catalog import ROOT, REPO, seed_records

API = 'https://api.github.com'
START = dt.date(2008, 1, 1)
MAX_RESULTS = 1000
PER_PAGE = 100
GITHUB_LINK = re.compile(r'https?://github\.com/([A-Za-z0-9][A-Za-z0-9-]*)/([A-Za-z0-9_.-]+)', re.I)
RESERVED = {'topics', 'search', 'orgs', 'users', 'settings', 'login', 'sponsors', 'features', 'marketplace', 'collections', 'about', 'site', 'apps', 'events', 'explore', 'trending', 'customer-stories', 'pricing', 'contact', 'security', 'notifications', 'new', 'pulls', 'issues'}

class Paused(Exception): pass
class RequestError(Exception): pass


def atomic_json(path, data):
    path=Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    # Exclusive random sibling prevents clobbering an existing '<output>.tmp' input.
    content=json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+'\n'
    tmp=None
    try:
        with tempfile.NamedTemporaryFile(mode='w',encoding='utf-8',newline='\n',
                                         prefix='.'+path.name+'.',suffix='.tmp',
                                         dir=path.parent,delete=False) as f:
            tmp=Path(f.name);f.write(content);f.flush();os.fsync(f.fileno())
        os.replace(tmp,path)
    finally:
        if tmp is not None and tmp.exists():tmp.unlink()


def load_json(path, fallback):
    return json.loads(path.read_text(encoding='utf-8')) if path.exists() else fallback


def valid_name(name):
    return bool(isinstance(name, str) and REPO.fullmatch(name) and name.split('/')[0].lower() not in RESERVED and name.split('/')[1] not in {'.','..'})


def extract_links(text):
    names = {}
    for m in GITHUB_LINK.finditer(text):
        name = '/'.join(m.groups()).removesuffix('.git').rstrip('.')
        if valid_name(name): names[name.lower()] = name
    return sorted(names.values(), key=str.lower)


class GitHubRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        target=urllib.parse.urlsplit(newurl)
        if target.scheme!='https' or target.hostname!='api.github.com' or target.username or target.password or target.port not in (None,443):
            raise RequestError('refused redirect outside GitHub API')
        return super().redirect_request(req,fp,code,msg,headers,newurl)

class Client:
    def __init__(self, token='', budget=500):
        self.token = token
        self.budget = budget
        self.calls = 0
        self.last = {}
        self.reset = {}

    def get(self, path, params=None):
        if not path.startswith('/') or path.startswith('//'):
            raise ValueError('API path must be relative')
        url = API + path + (('?' + urllib.parse.urlencode(params)) if params else '')
        bucket = 'code' if path == '/search/code' else 'search' if path.startswith('/search/') else 'core'
        interval = (6.5 if bucket == 'code' or (bucket == 'search' and not self.token) else 2.1 if bucket == 'search' else 0.25 if self.token else 1.1)
        for attempt in range(4):
            if self.calls >= self.budget: raise Paused('request budget exhausted; resume later')
            delay = max(interval - (time.monotonic() - self.last.get(bucket,0)), self.reset.get(bucket,0)-time.time())
            if delay > 120: raise Paused('rate limit reset is more than two minutes away')
            if delay > 0: time.sleep(delay)
            headers = {'Accept':'application/vnd.github+json', 'X-GitHub-Api-Version':'2022-11-28', 'User-Agent':'slopward-discovery'}
            if self.token: headers['Authorization'] = 'Bearer ' + self.token
            self.calls += 1
            self.last[bucket] = time.monotonic()
            try:
                with urllib.request.build_opener(GitHubRedirect()).open(urllib.request.Request(url, headers=headers), timeout=35) as r:
                    if r.headers.get('X-RateLimit-Remaining') == '0':
                        try: self.reset[bucket] = int(r.headers.get('X-RateLimit-Reset','0')) + 2
                        except ValueError: pass
                    return json.load(r)
            except urllib.error.HTTPError as e:
                if e.code in (403,429):
                    retry = e.headers.get('Retry-After')
                    remaining = e.headers.get('X-RateLimit-Remaining')
                    reset = e.headers.get('X-RateLimit-Reset')
                    if retry:
                        try: wait = int(retry)
                        except ValueError: wait = 60
                    elif remaining == '0' and reset:
                        wait = max(1, int(reset)-int(time.time())+2)
                    else: wait = 60 * 2**attempt
                    if wait > 120 or attempt == 3:
                        raise Paused(f'GitHub returned HTTP {e.code}; resume after rate limit or access issue') from None
                    time.sleep(max(wait, 1))
                elif e.code==401:
                    raise Paused('GitHub authentication failed; check token and resume') from None
                elif e.code in (500,502,503,504):
                    if attempt == 3: raise Paused(f'HTTP {e.code}; pending task retained') from None
                    time.sleep(2**attempt)
                else: raise RequestError(f'HTTP {e.code}') from None
            except (urllib.error.URLError, TimeoutError, OSError, ValueError) as e:
                if attempt == 3: raise Paused(f'network or response failure: {type(e).__name__}; pending task retained') from None
                time.sleep(2**attempt)
        raise RequestError('retry budget exhausted')


def query_task(q, endpoint='repositories', group='keyword', **extra):
    return {'type': 'search', 'endpoint':endpoint,'q':q,'group':group,'page':1,**extra}


def initial_tasks(matrix, profile, include_code, today):
    tasks=[]
    for row in matrix['repository_queries']:
        if row['profile']=='core' or profile=='full':
            tasks.append(query_task(row['q'], group=row['group'], start=str(START), end=str(today)))
    tasks.extend({'type':'index','repo':r} for r in matrix['readme_indexes'])
    if include_code:
        tasks.extend(query_task(r['q'], 'code', r['group']) for r in matrix['code_queries'])
    return tasks


def rendered_query(task):
    q = task['q']+' is:public'
    if task['endpoint']=='repositories':
        q += f' fork:true created:{task["start"]}..{task["end"]}'
        if 'stars_low' in task: q += f' stars:{task["stars_low"]}..{task["stars_high"]}'
    return q


def split_task(task):
    """Return disjoint date ranges; exceptionally dense single dates split by stars."""
    if task['endpoint']!='repositories': return []
    lo, hi = dt.date.fromisoformat(task['start']), dt.date.fromisoformat(task['end'])
    if lo < hi:
        mid = lo + (hi-lo)//2
        return [{**task,'start':str(lo),'end':str(mid),'page':1}, {**task,'start':str(mid+dt.timedelta(days=1)),'end':str(hi),'page':1}]
    a,b = task.get('stars_low',0), task.get('stars_high',100_000_000)
    if a < b:
        mid=(a+b)//2
        return [{**task,'stars_low':a,'stars_high':mid,'page':1},{**task,'stars_low':mid+1,'stars_high':b,'page':1}]
    return []


def add_candidate(candidates, name, source, item=None):
    if not valid_name(name): return
    if item is not None and item.get('private') is not False: return
    key=name.lower()
    record=candidates.setdefault(key,{'repo':name,'url':'https://github.com/'+name,'status':'unreviewed','sources':[]})
    if source not in record['sources']:
        record['sources'].append(source)
        record['sources'].sort()
    if item is not None:
        for k in ('id','description','language','stargazers_count','fork','archived','created_at','pushed_at','topics','default_branch'):
            if k in item: record[k]=item[k]
        license = item.get('license')
        if 'license' in item: record['license_spdx'] = license.get('spdx_id') if isinstance(license,dict) else None
        record['repo']=name
        record['url']='https://github.com/'+name
        record['public_metadata_seen']=True
    else:
        record.setdefault('public_metadata_seen',False)


def process(task, client, candidates):
    """One task -> replacement tasks and coverage events. No discovered code is run."""
    if task['type']=='index':
        repo=task['repo']
        meta=client.get('/repos/'+repo)
        if meta.get('private') is not False:
            raise RequestError('index is not confirmed public')
        result=client.get('/repos/'+repo+'/readme')
        if result.get('encoding')!='base64' or not result.get('content'):
            raise RequestError('README not available as base64')
        text=base64.b64decode(result['content']).decode('utf-8',errors='replace')
        links=extract_links(text)
        for name in links: add_candidate(candidates,name,'README:'+repo)
        return [], [{'kind':'index','repo':repo,'links':len(links),'status':'complete'}]
    q=rendered_query(task)
    page=task['page']
    result=client.get('/search/'+task['endpoint'], {'q':q,'per_page':PER_PAGE,'page':page,'sort':'stars' if task['endpoint']=='repositories' else 'indexed','order':'desc'})
    count=int(result['total_count'])
    incomplete=bool(result.get('incomplete_results'))
    event={'kind':'search','query':q,'endpoint':task['endpoint'],'page':page,'reported_total':count,'returned':len(result.get('items',[])),'incomplete_results':incomplete}
    for item in result.get('items',[]):
        meta=item if task['endpoint']=='repositories' else item.get('repository',{})
        add_candidate(candidates,meta.get('full_name',''),('query:' if task['endpoint']=='repositories' else 'code:')+task['q'],meta)
    if page==1 and (count>MAX_RESULTS or incomplete):
        children=split_task(task)
        if children:
            event['status']='partitioned'
            return children,[event]
    last=page*PER_PAGE>=min(count,MAX_RESULTS) or not result.get('items')
    expected=min(PER_PAGE,max(0,min(count,MAX_RESULTS)-(page-1)*PER_PAGE))
    event['status']='partial' if incomplete or count>MAX_RESULTS or event['returned']<expected else ('complete' if last else 'page')
    return ([] if last else [{**task,'page':page+1}]),[event]


def report(state, candidates, seeds, calls, reason):
    counts=Counter(e['status'] for e in state['events'])
    aliases=Counter(r.get('id') for r in candidates.values() if r.get('id') is not None)
    return {'status': 'paused' if state['pending'] else ('finished_with_gaps' if counts['failed'] or counts['partial'] else 'finished_within_search_scope'), 'reason':reason, 'profile':state['profile'], 'include_code':state['include_code'], 'initial_tasks':state['initial_tasks'], 'pending_tasks':len(state['pending']), 'calls_this_run':calls,'event_counts':dict(counts),'candidate_count':len(candidates),'new_vs_seed':len(set(candidates)-seeds),'possible_renamed_repo_id_duplicates':sum(v-1 for v in aliases.values() if v>1),'events':state['events'], 'limitations':['Search indexes can omit public repositories; private repositories excluded.', 'Incomplete or saturated terminal searches are logged, not called exhaustive.', 'README links are unverified discovery leads; false positives and forks may remain.', 'No minimum stars filter. Core and full searches are keyword-driven.']}


def main():
    # Compatibility entry point: v2 resumes automatically and defaults to a separate output directory.
    from registry import main as registry_main
    return registry_main([arg for arg in sys.argv[1:] if arg != '--resume'])

if __name__=='__main__': sys.exit(main())
