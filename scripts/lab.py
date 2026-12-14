"""Benchmark first-party checks and imported predictions; no claims beyond labeled corpus."""
from collections import Counter
import json
import time
from pathlib import Path
from adapters import load
from catalog import ROOT
from engine import config,plan,execute,engine_id
from evaluate import evaluate
from quality import inside,sha,scan_text
from registry import digest


def score(cases,predictions):
    result=evaluate(cases,predictions);codes=sorted({d for c in cases+predictions for d in c['defects']});per={}
    actual={r['id']:set(r['defects']) for r in predictions}
    for code in codes:
        tp=fp=fn=0
        for c in cases:
            a=code in c['defects'];b=code in actual[c['id']];tp+=a and b;fp+=not a and b;fn+=a and not b
        per[code]={'tp':tp,'fp':fp,'fn':fn,'precision':tp/(tp+fp) if tp+fp else None,'recall':tp/(tp+fn) if tp+fn else None}
    result['per_defect']=per;return result


def comparison(b,c):
    if b['recall'] is None or c['recall'] is None or b['clean_case_false_alarm_rate'] is None or c['clean_case_false_alarm_rate'] is None:return 'UNDEFINED'
    return 'IMPROVED' if c['recall']>=b['recall'] and c['clean_case_false_alarm_rate']<=b['clean_case_false_alarm_rate'] and c['false_positives']<=b['false_positives'] and (c['recall']>b['recall'] or c['clean_case_false_alarm_rate']<b['clean_case_false_alarm_rate'] or c['false_positives']<b['false_positives']) else 'NOT_IMPROVED'


def local_lab(corpus,split='all'):
    corpus=Path(corpus).resolve();base=corpus.parent;data=load(corpus)
    cases=[c for c in data['cases'] if split=='all' or c['split']==split]
    if not cases:raise ValueError('empty split')
    seen=set();pred=[];baseline=[];timing={'baseline_ms':0.,'candidate_ms':0.};fingerprints={};unavailable=[]
    for c in cases:
        root=inside(base,c['project']); cfg=config(root,root/'slopward.project.json');p=plan(root,cfg)
        # Prevent identical project contents from contaminating across cases.
        fp=digest({'config':cfg,'files':p['snapshot']['files']})
        if fp in seen:raise ValueError('duplicate case content')
        seen.add(fp);fingerprints[c['id']]=fp
        t=time.perf_counter();old=[]
        for a in cfg['artifacts']:
            if Path(a).suffix.lower() in ('.txt','.md','.rst'):old.extend(x['rule'] for x in scan_text(inside(root,a))['findings'])
        timing['baseline_ms']+=(time.perf_counter()-t)*1000;baseline.append({'id':c['id'],'defects':sorted(set(old))})
        t=time.perf_counter();new=[]
        for task in p['tasks']:
            r=execute(root,task)
            if r['status']=='NOT_TESTED':unavailable.append({'id':c['id'],'check':task['id'],'error':r.get('error')})
            new.extend(f['code'] for f in r['findings'])
        timing['candidate_ms']+=(time.perf_counter()-t)*1000;pred.append({'id':c['id'],'defects':sorted(set(new))})
    if unavailable:raise ValueError('benchmark incomplete: '+str(unavailable))
    b=score(cases,baseline);n=score(cases,pred)
    return {'schema':1,'status':'MEASURED','subject':{'builtin_engine':engine_id()},'corpus_sha256':digest({'labels':cases,'inputs':fingerprints}),'split':split,'corpus_type':'bundled synthetic fixtures, not independent production data','baseline_definition':'v2 text-hint scanner only (not all v2 features)','baseline_metrics':b,'metrics':n,'baseline_comparison':comparison(b,n),'timing_ms':{k:round(v,3) for k,v in timing.items()},'predictions':pred,'notice':'All defects and clean cases are synthetic; advisory warnings count as predictions. No upstream code was benchmarked.'}


def imported_lab(cases_file,baseline_file,prediction_file,repo,commit):
    from discover import valid_name
    import re
    if not valid_name(repo) or not re.fullmatch(r'[a-f0-9]{40}',commit):raise ValueError('pinned upstream identity required')
    cases=load(cases_file);b=score(cases,load(baseline_file));n=score(cases,load(prediction_file))
    protocol=digest({'evaluator':sha(ROOT/'scripts/evaluate.py'),'score':sha(ROOT/'scripts/lab.py'),'definition':'exact labeled defects and clean false alarms; imported full corpus'})
    return {'schema':1,'status':'MEASURED','subject':{'repo':repo,'commit':commit},'corpus_sha256':sha(Path(cases_file)),'split':'all-imported','protocol_sha256':protocol,'metrics':n,'baseline_metrics':b,'baseline_comparison':comparison(b,n),'prediction_sha256':sha(Path(prediction_file)),'baseline_sha256':sha(Path(baseline_file)),'notice':'Imported predictions only; caller must independently verify their actual execution, corpus provenance and license. This is not automatic qualification. Matching corpus/evaluator identity is necessary but does not prove equivalent execution settings.'}
