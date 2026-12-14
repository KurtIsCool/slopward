#!/usr/bin/env python3
"""Search the catalog locally, or inspect an upstream repository without executing it."""
import argparse
import base64
import hashlib
import json
import os
from pathlib import Path
import sys
import urllib.parse
from catalog import ROOT, seed_records
from discover import Client, Paused, RequestError, valid_name, atomic_json, load_json, extract_links


def all_rows(candidate_file=None):
    rows={r['repo'].lower():{**r,'status':'curated lead','sources':[r['source']]} for r in seed_records()}
    for r in load_json(candidate_file or ROOT/'data/candidates.json',[]):
        key=r['repo'].lower()
        matches=[a.lower() for a in r.get('aliases',[r['repo']]) if a.lower() in rows and rows[a.lower()].get('scope') in ('core','adjacent')]
        if key in rows or matches:
            target=key if key in rows else matches[0]
            rows[target]['sources']=sorted(set(rows[target]['sources']+r.get('sources',[])))
        else:
            rows[key]={**r,'scope':'candidate','category':'unclassified','status':'unreviewed'}
    return list(rows.values())


def search(query='',category=None,scope=None,rows=None):
    rows=all_rows() if rows is None else rows
    words=query.lower().split()
    out=[]
    for r in rows:
        if category and category!=r.get('category'):continue
        if scope and scope!=r.get('scope'):continue
        name=r['repo'].lower()
        hay=' '.join([name,r.get('description') or '',r.get('category',''), ' '.join(r.get('sources',[]))]).lower()
        if not all(w in hay for w in words):continue
        score=sum(10 if w in name else 2 if w in (r.get('description') or '').lower() else 1 for w in words)
        score+=3 if r.get('scope')=='core' else 1 if r.get('scope')=='adjacent' else 0
        out.append((score,r))
    return [r for _,r in sorted(out,key=lambda p:(-p[0],p[1]['repo'].lower()))]


def inspect(repo,client,include_tree=False):
    if not valid_name(repo):raise ValueError('expected a public owner/repository')
    meta=client.get('/repos/'+repo)
    if meta.get('private') is not False:raise ValueError('repository not confirmed public')
    canonical=meta.get('full_name',repo)
    if not valid_name(canonical):raise ValueError('invalid canonical repository')
    branch=meta['default_branch'];commit=client.get('/repos/'+canonical+'/commits/'+urllib.parse.quote(branch,safe=''))
    sha=commit.get('sha','')
    if len(sha)!=40 or any(c not in '0123456789abcdefABCDEF' for c in sha):raise ValueError('commit SHA unavailable')
    r={'repo':canonical,'url':'https://github.com/'+canonical,'id':meta.get('id'),'commit':sha,'branch':branch,'archived':meta.get('archived'),'fork':meta.get('fork'),'license_spdx':(meta.get('license') or {}).get('spdx_id'),'pushed_at':meta.get('pushed_at'),'description':meta.get('description'),'topics':meta.get('topics',[]),'review_status':'metadata inspected; NOT evaluated','evidence':[],'limitations':[]}
    try:
        readme=client.get('/repos/'+canonical+'/readme',{'ref':sha})
        if readme.get('encoding')!='base64' or not readme.get('content'):raise ValueError('README not inline')
        content=base64.b64decode(readme['content'],validate=False)
        r['evidence'].append({'path':readme.get('path','README.md'),'blob_sha':readme.get('sha'),'sha256':hashlib.sha256(content).hexdigest(),'url':r['url']+'/blob/'+sha+'/'+urllib.parse.quote(readme.get('path','README.md'))})
        r['linked_repository_leads']=extract_links(content.decode(errors='replace'))
    except (ValueError,RequestError) as e:r['limitations'].append('README not inspected: '+str(e))
    if include_tree:
        tree_sha=commit.get('commit',{}).get('tree',{}).get('sha',sha)
        try:
            tree=client.get('/repos/'+canonical+'/git/trees/'+tree_sha,{'recursive':'1'})
            paths=[i['path'] for i in tree.get('tree',[]) if i.get('type')=='blob']
            r['tree_truncated']=bool(tree.get('truncated'))
            r['interesting_paths']=[p for p in paths if p.rsplit('/',1)[-1].lower() in ('skill.md','agents.md','claude.md','gemini.md','license','license.md','pyproject.toml','package.json','dockerfile') or p.startswith(('.github/workflows/','tests/','evals/','hooks/'))][:150]
            r['tree_paths_total']=len(paths)
            if r['tree_truncated']:r['limitations'].append('Git tree truncated by API')
        except RequestError as e:r['limitations'].append('tree not inspected: '+str(e))
    r['limitations'].append('License field is API metadata, not a legal review. No upstream code executed. Read evidence at the exact revision and test it before adoption.')
    return r


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);subs=p.add_subparsers(dest='cmd',required=True)
    f=subs.add_parser('find');f.add_argument('query',nargs='?',default='');f.add_argument('--category');f.add_argument('--scope',choices=('core','adjacent','candidate'));f.add_argument('--limit',type=int,default=20);f.add_argument('--candidates',type=Path);f.add_argument('--json',action='store_true')
    i=subs.add_parser('inspect');i.add_argument('repo');i.add_argument('--tree',action='store_true');i.add_argument('--output',type=Path,default=ROOT/'reviews')
    a=p.parse_args(argv)
    if a.cmd=='find':
        rows=search(a.query,a.category,a.scope,all_rows(a.candidates))[:max(0,a.limit)]
        if a.json:print(json.dumps(rows,indent=2,ensure_ascii=False))
        else:
            for r in rows:print(f"{r['repo']} [{r['scope']}; {r['status']}] {r.get('description') or '(not reviewed)'}\n  {r['url']}")
        return 0
    try:
        r=inspect(a.repo,Client(os.getenv('GH_TOKEN') or os.getenv('GITHUB_TOKEN',''),12),a.tree)
        out=a.output/(r['repo'].replace('/','--')+'.json');atomic_json(out,r);print(out)
        return 0
    except (ValueError,Paused,RequestError) as e:print(str(e),file=sys.stderr);return 2

if __name__=='__main__':sys.exit(main())
