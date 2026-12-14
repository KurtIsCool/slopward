"""Slopward platform CLI. All network and third-party execution are explicit opt-ins."""
import argparse
import json
import os
from pathlib import Path
import sys
from catalog import ROOT
from discover import atomic_json,Client
from adapters import load
from engine import config,plan,run,compile_context
from ops import release_init,release_record,release_check,repair_proposal,assess_proposal
from lab import local_lab,imported_lab
from qualification import Qualification,expand_links
from sandbox import run_sandbox
from routing import route
from journal import journal,dashboard


def main(argv):
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='cmd',required=True)
    def project(parser):
        parser.add_argument('--root',type=Path,default=Path('.'));parser.add_argument('--config',type=Path,default=Path('slopward.project.json'))
    def output(parser):parser.add_argument('--output',type=Path)
    for name in ('plan','run','compile','repair','repair-check','release'):
        c=s.add_parser(name);project(c);output(c)
        if name=='run':c.add_argument('--jobs',type=int,default=4);c.add_argument('--cache',type=Path);c.add_argument('--no-cache',action='store_true');c.add_argument('--refresh',action='store_true');c.add_argument('--journal',type=Path)
        if name=='compile':c.add_argument('--budget',type=int,default=5000)
        if name in ('repair','repair-check'):c.add_argument('artifact');c.add_argument('--proposal',type=Path,required=True)
        if name=='release':
            c.add_argument('action',choices=('init','record','check'));c.add_argument('--report',type=Path,required=True);c.add_argument('--review',type=Path,default=Path('slopward.release.json'));c.add_argument('--gate');c.add_argument('--status',choices=('PASS','FAIL','NOT_TESTED','NA'));c.add_argument('--reviewer',default='');c.add_argument('--reason',default='');c.add_argument('--evidence',nargs='*',default=[])
    c=s.add_parser('lab');c.add_argument('--corpus',type=Path,default=ROOT/'examples/benchmarks/corpus.json');c.add_argument('--split',choices=('all','development','validation'),default='all');output(c)
    c=s.add_parser('compare');c.add_argument('cases',type=Path);c.add_argument('baseline',type=Path);c.add_argument('predictions',type=Path);c.add_argument('--repo',required=True);c.add_argument('--commit',required=True);output(c)
    c=s.add_parser('qualify');c.add_argument('action',choices=('seed','list','add','history'));c.add_argument('--db',type=Path,default=Path('.slopward/qualification.sqlite3'));c.add_argument('--review',type=Path);c.add_argument('--evidence-root',type=Path,default=Path('.'));c.add_argument('--id');output(c)
    c=s.add_parser('expand');c.add_argument('repos',nargs='+');c.add_argument('--directory',type=Path,default=Path('discovery-output'));c.add_argument('--max-repos',type=int,default=20);c.add_argument('--depth',type=int,default=2);c.add_argument('--max-requests',type=int,default=100);output(c)
    c=s.add_parser('route');c.add_argument('domain');c.add_argument('--db',type=Path,default=Path('.slopward/qualification.sqlite3'));c.add_argument('--evidence-root',type=Path,default=Path('.'));c.add_argument('--max-tools',type=int,default=3);c.add_argument('--max-context',type=int,default=6000);c.add_argument('--max-runtime-ms',type=int,default=10000);c.add_argument('--cohort');output(c)
    c=s.add_parser('history');c.add_argument('journal',type=Path);output(c)
    c=s.add_parser('dashboard');c.add_argument('report',type=Path);c.add_argument('--html',type=Path,required=True);output(c)
    c=s.add_parser('sandbox');c.add_argument('manifest',type=Path);c.add_argument('--root',type=Path,default=Path('.'));c.add_argument('--execute',action='store_true');output(c)
    a=p.parse_args(argv)
    try:
        # Validate output collisions before any command can create files or databases.
        write_paths=[a.output] if a.output is not None else []
        if a.cmd=='run':
            if not a.no_cache:write_paths.append(a.cache or a.root.resolve()/'.slopward/cache.sqlite3')
            if a.journal is not None:write_paths.append(a.journal)
        if a.cmd=='repair':write_paths.append(a.proposal)
        if a.cmd=='release' and a.action in ('init','record'):write_paths.append(a.review)
        if a.cmd=='dashboard':write_paths.append(a.html)
        normalized=[x.resolve() for x in write_paths]
        if len(normalized)!=len(set(normalized)):raise ValueError('output paths must be distinct')
        read_paths=[]
        if a.cmd in ('qualify','route'):read_paths.append(a.db)
        if a.cmd=='qualify' and a.review is not None:read_paths.append(a.review)
        if a.cmd=='history':read_paths.append(a.journal)
        if a.cmd=='lab':read_paths.append(a.corpus)
        if a.cmd=='compare':read_paths.extend([a.cases,a.baseline,a.predictions])
        if a.cmd=='sandbox':read_paths.append(a.manifest)
        if a.output is not None and a.output.resolve() in {x.resolve() for x in read_paths}:
            raise ValueError('output path overlaps command input')
        if a.cmd in ('plan','run','compile','repair','repair-check','release'):
            root=a.root.resolve();cfg=config(root,root/a.config)
            protected={ (root/x).resolve() for x in cfg['artifacts']+cfg.get('dependencies',[])}|{(root/a.config).resolve()}
            if a.cmd=='repair-check' and a.output is not None and a.output.resolve()==a.proposal.resolve():
                raise ValueError('output path overlaps proposal input')
            if a.cmd=='release' and a.output is not None and a.output.resolve() in {a.report.resolve(),a.review.resolve()}:
                raise ValueError('output path overlaps release input or review record')
            if a.cmd=='release' and a.review.resolve()==a.report.resolve():
                raise ValueError('release review must be separate from the run report')
            for out in (a.output,getattr(a,'cache',None),getattr(a,'journal',None),getattr(a,'review',None),getattr(a,'proposal',None)):
                if out is not None and out.resolve() in protected:raise ValueError('output path overlaps protected project input')
            if a.cmd=='run' and not a.no_cache and (a.cache or root/'.slopward/cache.sqlite3').resolve() in protected:raise ValueError('cache path overlaps protected project input')
            if a.cmd=='plan':r=plan(root,cfg)
            elif a.cmd=='run':
                r=run(root,cfg,None if a.no_cache else a.cache or root/'.slopward/cache.sqlite3',a.jobs,a.refresh)
                if a.journal:journal(a.journal,r)
            elif a.cmd=='compile':r=compile_context(cfg,a.budget)
            elif a.cmd=='repair':r=repair_proposal(root,cfg,a.artifact,a.proposal)
            elif a.cmd=='repair-check':r=assess_proposal(root,cfg,a.artifact,a.proposal)
            else:
                report=load(a.report)
                if a.action=='init':
                    if a.review.exists():raise ValueError('review already exists')
                    r=release_init(root,cfg,report);atomic_json(a.review,r)
                elif a.action=='record':
                    if not a.gate or not a.status:raise ValueError('gate and status required')
                    r=release_record(root,cfg,report,load(a.review),a.gate,a.status,a.reviewer,a.reason,a.evidence);atomic_json(a.review,r)
                else:r=release_check(root,cfg,report,load(a.review))
        elif a.cmd=='lab':r=local_lab(a.corpus,a.split)
        elif a.cmd=='compare':r=imported_lab(a.cases,a.baseline,a.predictions,a.repo,a.commit)
        elif a.cmd=='qualify':
            q=Qualification(a.db)
            try:
                if a.action=='seed':r={'added':sum(q.add(x) for x in load(ROOT/'data/inspected-upstreams.json')),'notice':'Pinned README inspection only; no approvals'}
                elif a.action=='add':
                    if not a.review:raise ValueError('review file required')
                    r={'added':q.add(load(a.review),a.evidence_root)}
                elif a.action=='history':
                    if not a.id:raise ValueError('GitHub ID required')
                    r=q.history(a.id)
                else:r=q.rows()
            finally:q.close()
        elif a.cmd=='expand':
            if not 1<=a.max_requests<=2000:raise ValueError('request budget out of range')
            r=expand_links(a.repos,Client(os.getenv('GH_TOKEN') or os.getenv('GITHUB_TOKEN',''),a.max_requests),a.directory/'registry.sqlite3',a.directory/'recursive-state.json',a.max_repos,a.depth)
        elif a.cmd=='route':
            q=Qualification(a.db)
            try:r=route(q.rows(),a.domain,a.evidence_root,a.max_tools,a.max_context,a.max_runtime_ms,cohort=a.cohort)
            finally:q.close()
        elif a.cmd=='history':r=journal(a.journal)
        elif a.cmd=='dashboard':
            if a.html.resolve()==a.report.resolve() or a.output is not None and a.output.resolve() in {a.report.resolve(),a.html.resolve()}:
                raise ValueError('dashboard output overlaps input or another output')
            r=dashboard(load(a.report),a.html)
        else:r=run_sandbox(a.root,load(a.manifest),a.execute)
        if a.output:atomic_json(a.output,r)
        print(json.dumps(r,ensure_ascii=False,indent=2));return 1 if isinstance(r,dict) and r.get('status') in ('BLOCKED','NOT_TESTED','PARTIAL','NEEDS_VERIFICATION','NEEDS_COMPARABLE_EVIDENCE','PROPOSAL_REGRESSION') else 0
    except (ValueError,OSError,TypeError,KeyError,AttributeError,RuntimeError) as e:print(str(e),file=sys.stderr);return 2
