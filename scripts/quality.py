#!/usr/bin/env python3
"""Evidence-bound release gates. A recorded review is an attestation, not an automatic quality guarantee."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
from discover import atomic_json
from catalog import ROOT

STATUSES={'PASS','FAIL','NOT_TESTED','NA'}


def inside(base, value):
    base=Path(base).resolve();path=(base/value).resolve()
    if not path.is_relative_to(base):raise ValueError(f'path outside review root: {value}')
    return path


def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
    return h.hexdigest()


def ref(base, path):
    p=inside(base,path)
    if not p.is_file() or p.stat().st_size==0:raise ValueError(f'nonexistent or empty evidence: {path}')
    return {'path':p.relative_to(Path(base).resolve()).as_posix(),'sha256':sha(p)}


def profile(name):
    if not re.fullmatch(r'[a-z0-9-]+',name):raise ValueError('invalid profile name')
    return json.loads((ROOT/'profiles'/f'{name}.json').read_text(encoding='utf-8'))


def initialize(name, artifacts, base):
    cfg=profile(name)
    if not artifacts:raise ValueError('at least one deliverable required')
    return {'schema':1,'profile':name,'profile_sha256':sha(ROOT/'profiles'/f'{name}.json'),'artifacts':[ref(base,a) for a in artifacts], 'gates':[{'id':g['id'],'requirement':g['requirement'],'status':'NOT_TESTED','reviewer':'','reason':'','evidence':[]} for g in cfg['gates']]}


def record(manifest,gate,status,reviewer,reason,evidence,base):
    if status not in STATUSES:raise ValueError('invalid status')
    if status!='NOT_TESTED' and (not reviewer.strip() or not reason.strip()):raise ValueError('reviewer and explanation required')
    if status=='PASS' and not evidence:raise ValueError('PASS requires at least one nonempty evidence file')
    if status=='NA' and not next((g for g in profile(manifest['profile'])['gates'] if g['id']==gate),{}).get('allow_na',False):raise ValueError('gate may not be waived')
    target=next((g for g in manifest['gates'] if g['id']==gate),None)
    if target is None:raise ValueError('unknown gate')
    target.update(status=status,reviewer=reviewer,reason=reason,evidence=[ref(base,p) for p in evidence])
    return manifest


def check(manifest,base):
    cfg=profile(manifest['profile']); required={g['id']:g for g in cfg['gates']}; seen=set(); problems=[]
    def check_ref(r):
        try:
            if ref(base,r['path'])['sha256']!=r['sha256']:problems.append(f"changed file: {r['path']}")
        except (OSError,ValueError,KeyError) as e:problems.append(str(e))
    if manifest.get('schema')!=1:problems.append('unknown schema')
    if manifest.get('profile_sha256')!=sha(ROOT/'profiles'/f"{manifest['profile']}.json"):problems.append('profile changed; create a fresh review')
    if not manifest.get('artifacts'):problems.append('no deliverables')
    for r in manifest.get('artifacts',[]):check_ref(r)
    for g in manifest.get('gates',[]):
        gid=g.get('id');status=g.get('status')
        if gid in seen or gid not in required:problems.append(f'duplicate or unknown gate: {gid}');continue
        seen.add(gid)
        if g.get('requirement')!=required[gid]['requirement']:problems.append(f'{gid}: requirement altered')
        if status not in STATUSES:problems.append(f'{gid}: invalid status')
        if status in ('FAIL','NOT_TESTED'):problems.append(f'{gid}: {status}')
        if status=='NA' and not required[gid].get('allow_na'):problems.append(f'{gid}: unauthorized waiver')
        if status in ('PASS','NA') and (not str(g.get('reviewer','')).strip() or not str(g.get('reason','')).strip()):problems.append(f'{gid}: missing reviewer or explanation')
        if status=='PASS' and not g.get('evidence'):problems.append(f'{gid}: no evidence')
        for r in g.get('evidence',[]):check_ref(r)
    for gid in sorted(set(required)-seen):problems.append(f'missing required gate: {gid}')
    return {'status':'BLOCKED' if problems else 'RECORDED_GATES_SATISFIED','problems':problems,'notice':'Verifies recorded attestations and file integrity only. Cannot establish review truth or aesthetic merit.'}


# Diagnostic hints only; they are not authorship classification or automatic failures.
PLACEHOLDER=re.compile(r'\b(?:lorem ipsum|TODO|FIXME|TBD|INSERT HERE)\b|\[(?:NEED|PLACEHOLDER|INSERT)[^\]]*\]',re.I)
CHAT_LEAK=re.compile(r'^\s*(?:as an AI language model|here(?:\'s| is) (?:the|your) (?:revised|updated|requested))\b',re.I)

def scan_text(path):
    text=Path(path).read_text(encoding='utf-8'); findings=[]; fence=None
    for i,line in enumerate(text.splitlines(),1):
        marker=re.match(r'^\s*(`{3,}|~{3,})',line)
        if marker:
            c=marker.group(1)[0]
            if not fence:fence=c
            elif fence==c:fence=None
            continue
        if fence:continue
        for code,rx in [('placeholder',PLACEHOLDER),('chat-leak',CHAT_LEAK)]:
            if rx.search(line):findings.append({'line':i,'rule':code,'excerpt':line.strip()[:150]})
    if not text.strip():findings.append({'line':1,'rule':'empty','excerpt':''})
    return {'file':str(path),'findings':findings,'status':'REVIEW' if findings else 'NO_MATCHED_HINTS','notice':'Hints only; clean text is not proof of quality or authorship.'}


def probe_media(path,width=None,height=None,require_audio=False,ffprobe='ffprobe'):
    p=Path(path).resolve()
    if not p.is_file():raise ValueError('media file missing')
    cp=subprocess.run([ffprobe,'-v','error','-protocol_whitelist','file,pipe','-show_streams','-show_format','-of','json',str(p)],capture_output=True,text=True,timeout=45,check=True)
    j=json.loads(cp.stdout);streams=j.get('streams',[]);videos=[s for s in streams if s.get('codec_type')=='video' and not s.get('disposition',{}).get('attached_pic')];audio=[s for s in streams if s.get('codec_type')=='audio'];problems=[]
    if not videos:problems.append('no video stream')
    else:
        v=videos[0]
        if width is not None and v.get('width')!=width:problems.append('unexpected encoded width')
        if height is not None and v.get('height')!=height:problems.append('unexpected encoded height')
    if require_audio and not audio:problems.append('no audio stream')
    try:
        if float(j.get('format',{}).get('duration',0))<=0:problems.append('nonpositive duration')
    except (TypeError,ValueError):problems.append('unknown duration')
    return {'status':'FAIL' if problems else 'PASS_METADATA_ONLY','file':str(p),'sha256':sha(p),'problems':problems,'video':[{k:v.get(k) for k in ('codec_name','width','height','avg_frame_rate','duration')} for v in videos],'audio_streams':len(audio),'duration':j.get('format',{}).get('duration'),'notice':'Stream metadata only; not playback, continuity, audio quality or creative review.'}


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='cmd',required=True)
    a=sub.add_parser('init');a.add_argument('profile');a.add_argument('artifacts',nargs='+');a.add_argument('--manifest',type=Path,default=Path('quality-review.json'));a.add_argument('--root',type=Path,default=Path('.'))
    b=sub.add_parser('record');b.add_argument('gate');b.add_argument('status',choices=sorted(STATUSES));b.add_argument('--reviewer',default='');b.add_argument('--reason',default='');b.add_argument('--evidence',nargs='*',default=[]);b.add_argument('--manifest',type=Path,default=Path('quality-review.json'));b.add_argument('--root',type=Path,default=Path('.'))
    c=sub.add_parser('check');c.add_argument('--manifest',type=Path,default=Path('quality-review.json'));c.add_argument('--root',type=Path,default=Path('.'))
    d=sub.add_parser('scan-text');d.add_argument('file',type=Path)
    e=sub.add_parser('probe-video');e.add_argument('file',type=Path);e.add_argument('--width',type=int);e.add_argument('--height',type=int);e.add_argument('--require-audio',action='store_true')
    args=p.parse_args(argv)
    try:
        if args.cmd=='init':
            if args.manifest.exists():raise ValueError('manifest already exists; choose a new file for a new review')
            result=initialize(args.profile,args.artifacts,args.root);atomic_json(args.manifest,result)
        elif args.cmd in ('record','check'):
            m=json.loads(args.manifest.read_text(encoding='utf-8'))
            if args.cmd=='record':result=record(m,args.gate,args.status,args.reviewer,args.reason,args.evidence,args.root);atomic_json(args.manifest,result)
            else:result=check(m,args.root)
        elif args.cmd=='scan-text':result=scan_text(args.file)
        else:result=probe_media(args.file,args.width,args.height,args.require_audio)
        print(json.dumps(result,ensure_ascii=False,indent=2));return 1 if result.get('status') in ('BLOCKED','FAIL') else 0
    except (OSError,ValueError,KeyError,subprocess.SubprocessError) as exc:print(str(exc),file=sys.stderr);return 2

if __name__=='__main__':sys.exit(main())
