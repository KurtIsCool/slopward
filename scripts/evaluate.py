"""Evaluate defect predictions against labeled cases, with explicit negative controls."""
import argparse
import json
from pathlib import Path
import sys
from quality import scan_text


def evaluate(cases, predictions):
    expected={};actual={}
    def valid(row):
        if not isinstance(row,dict) or not isinstance(row.get('id'),str) or not isinstance(row.get('defects'),list) or any(not isinstance(d,str) or not d for d in row['defects']):raise ValueError('each case requires string id and a list of defect IDs')
        return row['id'],set(row['defects'])
    for dest,rows in ((expected,cases),(actual,predictions)):
        for row in rows:
            i,v=valid(row)
            if i in dest:raise ValueError('duplicate case id: '+i)
            dest[i]=v
    if not expected or set(expected)!=set(actual):raise ValueError('prediction IDs must exactly match the labeled corpus; missing cases are not successes')
    tp=fp=fn=clean=clean_fp=0;detail=[]
    for i,want in expected.items():
        got=actual[i];a=want&got;b=got-want;c=want-got
        tp+=len(a);fp+=len(b);fn+=len(c)
        if not want:clean+=1;clean_fp+=bool(got)
        detail.append({'id':i,'matched':sorted(a),'false_positives':sorted(b),'missed':sorted(c)})
    precision=tp/(tp+fp) if tp+fp else None;recall=tp/(tp+fn) if tp+fn else None
    f1=(2*precision*recall/(precision+recall) if precision+recall else 0) if precision is not None and recall is not None else None
    return {'cases':len(expected),'positive_cases':len(expected)-clean,'negative_controls':clean,'true_positives':tp,'false_positives':fp,'false_negatives':fn,'precision':precision,'recall':recall,'f1':f1,'clean_case_false_alarm_rate':clean_fp/clean if clean else None,'detail':detail,'notice':'Performance on this labeled corpus only. Undefined denominators are null. Validate on representative held-out project defects; avoid universal efficacy claims.'}


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('cases',type=Path);p.add_argument('predictions',type=Path,nargs='?');p.add_argument('--scan-text',action='store_true',help='generate predictions using local text hints');p.add_argument('--min-recall',type=float);p.add_argument('--max-clean-false-alarm',type=float);a=p.parse_args(argv)
    try:
        cases=json.loads(a.cases.read_text(encoding='utf-8'))
        if a.scan_text:
            if a.predictions:p.error('choose predictions or --scan-text')
            base=a.cases.resolve().parent
            from quality import inside
            predictions=[{'id':c['id'],'defects':sorted({f['rule'] for f in scan_text(inside(base,c['file']))['findings']})} for c in cases]
        else:
            if a.predictions is None:p.error('predictions file or --scan-text required')
            predictions=json.loads(a.predictions.read_text(encoding='utf-8'))
        result=evaluate(cases,predictions);fails=[]
        if a.min_recall is not None and (result['recall'] is None or result['recall']<a.min_recall):fails.append('recall below requested target or undefined')
        if a.max_clean_false_alarm is not None and (result['clean_case_false_alarm_rate'] is None or result['clean_case_false_alarm_rate']>a.max_clean_false_alarm):fails.append('clean-control false alarm above requested target or undefined')
        result['target_failures']=fails;print(json.dumps(result,indent=2));return 1 if fails else 0
    except (OSError,ValueError,KeyError,TypeError) as e:print(str(e),file=sys.stderr);return 2

if __name__=='__main__':sys.exit(main())
