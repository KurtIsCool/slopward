"""Local opt-in run history and static, escaped report dashboard. No telemetry."""
import html
import json
from pathlib import Path
import sqlite3
from registry import digest,now


def summary(report):
    errors=[];hints=[]
    for r in report['results']:
        for f in r['findings']:
            row={'task':r['task']['id'],'code':f['code'],'location':f['location']}
            (errors if f['severity']=='error' else hints).append(row)
    cfg=report['snapshot']['config']
    profiles=cfg.get('profiles',[cfg.get('profile')])
    return {'snapshot_id':report['snapshot_id'],'profile':'+'.join(profiles),'profiles':profiles,'phase':cfg.get('phase','final'),'status':report['status'],'errors':errors,'hints':hints,'blockers':report['blockers'],'executed':report['executed'],'cache_hits':report['cache_hits'],'verification_gaps':report.get('verification_gaps',[]),'coverage':report.get('coverage',[])}


def journal(path,report=None):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True);db=sqlite3.connect(path)
    try:
        db.execute('CREATE TABLE IF NOT EXISTS history (id INTEGER PRIMARY KEY, observed TEXT NOT NULL, body TEXT NOT NULL)')
        if report is not None:
            with db:db.execute('INSERT INTO history(observed,body) VALUES(?,?)',(now(),json.dumps(summary(report))))
        rows=[{'observed':t,**json.loads(b)} for t,b in db.execute('SELECT observed,body FROM history ORDER BY id DESC LIMIT 100')];rows.reverse()
        if len(rows)>1:
            # Only compare same profile and phase; raw instance count is not a quality score.
            old=next((r for r in reversed(rows[:-1]) if (r['profile'],r['phase'])==(rows[-1]['profile'],rows[-1]['phase'])),None)
            if old:
                a={digest(x):x for x in old['errors']};b={digest(x):x for x in rows[-1]['errors']};delta={'new_errors':[b[k] for k in sorted(b.keys()-a.keys())],'resolved_error_instances':[a[k] for k in sorted(a.keys()-b.keys())]}
            else:delta=None
        else:delta=None
        return {'runs':rows,'latest_comparison':delta,'notice':'Local recorded findings only; compare equivalent scope. Resolved instance may also mean artifact removed; inspect snapshot changes.'}
    finally:db.close()


def dashboard(report,path):
    e=lambda x:html.escape(str(x),quote=True)
    rows=[]
    for r in report['results']:
        details=''.join('<li><strong>'+e(f['code'])+'</strong> '+e(f['location'])+' — '+e(f['evidence'])+'</li>' for f in r['findings'])
        if r.get('error'):details+='<li>'+e(r['error'])+'</li>'
        rows.append('<tr><td>'+e(r['task']['id'])+'</td><td>'+e(r['status'])+'</td><td>'+('cached' if r['cached'] else 'executed')+'</td><td><ul>'+details+'</ul></td></tr>')
    gates=''.join('<li><b>'+e(g['id'])+'</b> — '+e(g['requirement'])+'</li>' for g in report['manual_gates'])
    output='''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Slopward | Quality report</title><style>body{font:15px/1.6 system-ui,sans-serif;background:#101920;color:#e2eeea;max-width:1080px;margin:3rem auto;padding:0 1.2rem}h1{font-size:2.2rem;letter-spacing:-.04em}h2{margin-top:2rem}strong,b{color:#8ce0c8}small{color:#aabbb7}table{width:100%;border-collapse:collapse;overflow-wrap:anywhere}th,td{border-bottom:1px solid #435750;padding:.75rem;text-align:left;vertical-align:top}ul{margin:0;padding-left:1.1rem}.status{border-left:4px solid #8ce0c8;padding:1rem;background:#19272e}.scroll{overflow:auto}code{overflow-wrap:anywhere}</style><body><small>SLOPWARD / QUALITY ENGINE</small><h1>Production review</h1>'''
    cfg=report['snapshot']['config'];profiles=cfg.get('profiles',[cfg.get('profile')])
    coverage='<pre>'+e(json.dumps(report.get('coverage',[]),ensure_ascii=False,indent=2))+'</pre>'
    output+='<div class="status"><strong>'+e(report['status'])+'</strong><br>'+e(' + '.join(profiles))+' • '+str(report['executed'])+' checks executed • '+str(report['cache_hits'])+' cached<br><small>Snapshot <code>'+e(report['snapshot_id'])+'</code></small></div><h2>Automated evidence</h2><div class="scroll"><table><thead><tr><th>Check</th><th>Status</th><th>Execution</th><th>Findings</th></tr></thead><tbody>'+''.join(rows)+'</tbody></table></div><h2>Coverage and unverified dimensions</h2><div class="scroll">'+coverage+'</div><h2>Independent reviews still required</h2><ul>'+gates+'</ul><p>Automated checks cover only declared artifacts and rules. A clean report is not creative approval.</p></body></html>'
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True);path.write_text(output,encoding='utf-8');return {'status':'DASHBOARD_WRITTEN','path':str(path)}
