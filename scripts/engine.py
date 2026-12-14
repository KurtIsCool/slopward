"""Plan, execute, cache and bind first-party quality checks to exact project inputs."""
from concurrent.futures import ThreadPoolExecutor
import copy
import hashlib
import json
from pathlib import Path, PurePosixPath
import platform
import shutil
import sqlite3
import subprocess
import sys
import time
from adapters import ADAPTERS, load, finding, node_environment
from quality import inside, sha, profile
from registry import digest
from catalog import ROOT
from discover import atomic_json

TEXT={'.md','.txt','.rst'}; VIDEO={'.mp4','.mov','.mkv','.webm','.avi'}
ENGINE_FILES=('adapters.py','engine.py','quality.py','ops.py','registry.py','discover.py')

# A check's name is not a claim about every property of the artifact.
CHECK_SCOPES={
    'text-hints':('text-hints','A few contextual placeholder/chat-leak patterns; advisory only'),
    'plain-text':('text-integrity','UTF-8, non-whitespace text, and explicitly requested TXT final newline'),
    'python-syntax':('syntax','Python parser/compiler acceptance; project code is not executed'),
    'javascript-syntax':('syntax','Node syntax check; no execution, imports, or project module resolution'),
    'json-syntax':('serialization','JSON grammar, duplicate keys, and non-finite literals'),
    'media-preflight':('manifest-contract','Declared media manifest structure and bound references'),
    'media-metadata':('stream-metadata','Encoded stream metadata and explicitly declared requirements'),
    'media-decode':('decodability','Full encoded audio/video decode; no perceptual review'),
    'png-structure':('container-integrity','PNG signature, chunk checksums, and required chunks'),
    'wav-structure':('container-integrity','PCM metadata and available sample payload'),
    'office-container':('container-integrity','Required OOXML archive parts and ZIP CRC'),
}


def profile_names(cfg):
    """Use one legacy profile or an explicit composition; never pick a hidden primary."""
    if ('profile' in cfg)==('profiles' in cfg):
        raise ValueError('provide exactly one of profile or profiles')
    names=cfg.get('profiles',[cfg.get('profile')])
    if not isinstance(names,list) or not 1<=len(names)<=12 or any(not isinstance(n,str) or not n for n in names):
        raise ValueError('profiles must be a nonempty list of profile names')
    if len(names)!=len(set(names)):raise ValueError('duplicate profile')
    for name in names:profile(name)
    return list(names)


def gate_definitions(cfg):
    """Exact shared requirements are merged; distinct domain requirements stay separate."""
    names=profile_names(cfg)
    if len(names)==1:return [dict(g) for g in profile(names[0])['gates']]
    groups={}
    for name in sorted(names):
        for g in profile(name)['gates']:
            key=' '.join(g['requirement'].split())
            groups.setdefault(key,[]).append((name,g))
    result=[]
    for requirement,group in groups.items():
        source_ids=[n+':'+g['id'] for n,g in group]
        ids={g['id'] for _,g in group}
        if len(group)==1:gid=source_ids[0]
        else:gid='shared:'+(next(iter(ids)) if len(ids)==1 else digest(requirement)[:12])
        result.append({'id':gid,'requirement':group[0][1]['requirement'],
                       'allow_na':all(g.get('allow_na',False) for _,g in group),
                       'source_gates':source_ids})
    # Different requirements can share an upstream id; do not collapse their identities.
    counts={g['id']:sum(x['id']==g['id'] for x in result) for g in result}
    for g in result:
        if counts[g['id']]>1:g['id']+=':'+digest(g['requirement'])[:12]
    return sorted(result,key=lambda g:g['id'])


def uncovered_gate(artifact):
    return {'id':'coverage:'+digest(artifact)[:16],
            'artifact':artifact,'allow_na':False,
            'requirement':f'No built-in automated check supports {artifact}. Record an appropriate external or manual examination of this exact artifact, the acceptance criteria checked, and remaining gaps. Do not relabel it as automatically verified.'}


def required_gates(cfg,tasks):
    gates=gate_definitions(cfg)
    checked={t['artifact'] for t in tasks}
    return gates+[uncovered_gate(p) for p in cfg['artifacts'] if p not in checked]


def coverage_report(cfg,tasks,results=None):
    """Describe observed scope, never a quality percentage or an authorship score."""
    observed={r['task']['id']:r for r in results} if results is not None else {}
    coverage=[]
    for artifact in cfg['artifacts']:
        checks=[]
        for task in tasks:
            if task['artifact']!=artifact:continue
            dimension,scope=CHECK_SCOPES[task['adapter']]
            checks.append({'id':task['id'],'adapter':task['adapter'],'dimension':dimension,
                           'scope':scope,'advisory':task['advisory'],
                           'status':observed.get(task['id'],{}).get('status','PLANNED')})
        complete=[c for c in checks if c['status'] in ('PASS','FAIL','REVIEW')]
        if not checks:state='NO_AUTOMATED_CHECK'
        elif results is None:state='PLANNED'
        elif not complete:state='CHECKS_UNAVAILABLE'
        else:state='LIMITED_CHECKS_RUN'
        ext=Path(artifact).suffix.lower()
        if ext in ('.py','.js','.mjs','.cjs','.ts','.tsx','.jsx','.java','.rs','.go'):
            missing=[('behavior','No project behavior tests were executed.'),
                     ('security','Parser acceptance does not establish security.'),
                     ('integration','Imports, dependencies, target environment, and integration are not exercised.')]
            if ext in ('.js','.mjs','.cjs'):missing.append(('module-compatibility','Syntax acceptance does not validate the project module system or dependency resolution.'))
        elif ext in TEXT:
            missing=[('factual-support','Claims and sources are not fact-checked by text pattern hints.'),
                     ('meaning-and-voice','Meaning, audience fit, and intentional style require contextual review.')]
        elif ext=='.json':
            missing=[('domain-schema','Parsing does not validate an application-specific data schema.'),
                     ('factual-support','Values are not established as accurate by parsing.')]
        elif ext in VIDEO or ext in ('.png','.wav','.docx','.pptx','.xlsx'):
            missing=[('perceptual-quality','No rendered, visual, audible, or aesthetic review is performed.'),
                     ('content-accuracy','Container integrity does not establish semantic accuracy or continuity.')]
        else:
            missing=[('format-and-behavior','No built-in parser or behavioral test supports this artifact type.'),
                     ('content-quality','The actual artifact requires an appropriate external or manual examination.')]
        missing.append(('task-completion','Compliance with the user brief remains a recorded review requirement.'))
        coverage.append({'artifact':artifact,'format':ext or '(no extension)',
                         'coverage_status':state,'automated_checks':checks,
                         'checked_dimensions':sorted({c['dimension'] for c in complete}),
                         'verification_gaps':[{'dimension':d,'status':'NOT_TESTED','reason':reason} for d,reason in missing]})
    return coverage


def result_status(results,coverage):
    blockers=[r['task']['id'] for r in results if not r['task']['advisory'] and r['status'] in ('FAIL','NOT_TESTED')]
    if blockers:return 'BLOCKED',blockers
    if any(c['coverage_status'] in ('NO_AUTOMATED_CHECK','CHECKS_UNAVAILABLE') for c in coverage):
        return 'NEEDS_VERIFICATION',[]
    return 'CHECKS_COMPLETE_MANUAL_REVIEW_REQUIRED',[]


def engine_id():
    return digest({f:sha(ROOT/'scripts'/f) for f in ENGINE_FILES})


def normalize_path(root,p):
    if not isinstance(p,str) or not p or '\\' in p or PurePosixPath(p).is_absolute() or '..' in PurePosixPath(p).parts or ':' in p:
        raise ValueError('use relative forward-slash file paths: '+str(p))
    f=inside(root,p)
    if not f.is_file():raise ValueError('missing bound file: '+p)
    # Keep explicit lexical paths canonical; reject symlink aliases.
    if f.relative_to(Path(root).resolve()).as_posix()!=p:raise ValueError('noncanonical or symlink path: '+p)
    return p


def config(root, config_path):
    root=Path(root).resolve(); cfg=load(config_path)
    allowed={'schema','profile','profiles','artifacts','dependencies','media_manifest','instructions','require_final_newline','video','phase','constraints','optional_rules'}
    if not isinstance(cfg,dict) or set(cfg)-allowed or cfg.get('schema')!=1:raise ValueError('invalid project schema or unknown fields')
    names=profile_names(cfg);media_names=set(names)&{'asset-media','evidence-media'}
    if len(media_names)>1:raise ValueError('one media manifest cannot represent two media profile contracts; use separate projects')
    if cfg.get('phase','final') not in ('preflight','preview','final'):raise ValueError('invalid phase')
    paths=[]
    for key in ('artifacts','dependencies'):
        v=cfg.get(key,[])
        if not isinstance(v,list) or (key=='artifacts' and not v):raise ValueError(key+' must be a file list')
        paths.extend(normalize_path(root,p) for p in v)
    if len(paths)!=len(set(paths)):raise ValueError('duplicate bound path')
    if cfg.get('media_manifest') is not None and cfg['media_manifest'] not in paths:raise ValueError('media manifest must be a bound file')
    if media_names and not cfg.get('media_manifest'):raise ValueError('media profile requires a media manifest')
    if cfg.get('media_manifest') and not media_names:raise ValueError('media manifest only applies to media profiles')
    instructions=cfg.get('instructions',[])
    if not isinstance(instructions,list) or any(not isinstance(s,str) or not s.strip() for s in instructions):raise ValueError('instructions must be nonempty strings')
    constraints=cfg.get('constraints',{})
    if not isinstance(constraints,dict) or any(not isinstance(k,str) or not k.strip() or not isinstance(v,str) or not v.strip() for k,v in constraints.items()):raise ValueError('constraints must map names to nonempty string values')
    rules=cfg.get('optional_rules',[])
    if not isinstance(rules,list) or any(not isinstance(r,dict) or set(r)!={'id','key','value','text','profiles'} or any(not isinstance(r[k],str) or not r[k].strip() for k in ('id','key','value','text')) or not isinstance(r['profiles'],list) or any(not isinstance(x,str) for x in r['profiles']) for r in rules):raise ValueError('invalid optional rule definitions')
    if len({r['id'] for r in rules})!=len(rules):raise ValueError('duplicate optional rule ID')
    if type(cfg.get('require_final_newline',False))!=bool:raise ValueError('newline setting must be boolean')
    video=cfg.get('video',{})
    if not isinstance(video,dict) or set(video)-{'width','height','require_audio','decode_timeout'}:raise ValueError('invalid video options')
    for k in ('width','height','decode_timeout'):
        if k in video and (type(video[k])!=int or not 0<video[k]<=100000):raise ValueError('invalid video '+k)
    if 'require_audio' in video and type(video['require_audio'])!=bool:raise ValueError('require_audio must be boolean')
    if cfg.get('phase','final')=='final' and set(names)&{'asset-media','evidence-media','animation'} and not any(Path(p).suffix.lower() in VIDEO for p in cfg['artifacts']):raise ValueError('final animation/media phase requires an encoded video artifact')
    return cfg


def runtime_id(tasks):
    versions={'python':sys.version,'platform':platform.platform()}
    active={t['adapter'] for t in tasks}
    tools=['ffprobe'] if 'media-metadata' in active else []
    if 'media-decode' in active:tools.append('ffmpeg')
    if 'javascript-syntax' in active:tools.append('node')
    for t in tools:
        exe=shutil.which(t)
        if not exe:versions[t]=None;continue
        try:versions[t]={'path':exe,'version':subprocess.check_output([exe,'--version' if t=='node' else '-version'],timeout=5,stderr=subprocess.DEVNULL,env=node_environment() if t=='node' else None).decode(errors='replace').splitlines()[0],'sha256':sha(Path(exe))}
        except (OSError,subprocess.SubprocessError,IndexError):versions[t]='unavailable'
    return versions


def snapshot(root,cfg):
    paths=sorted(cfg['artifacts']+cfg.get('dependencies',[]))
    profiles={n:sha(ROOT/'profiles'/f'{n}.json') for n in sorted(profile_names(cfg))}
    return {'config':copy.deepcopy(cfg),'profile_sha256':next(iter(profiles.values())) if len(profiles)==1 else digest(profiles),'profile_hashes':profiles,'engine':engine_id(),'files':{p:sha(inside(root,p)) for p in paths}}


def plan(root,cfg):
    """Route by explicit artifact type and phase. No automatic upstream activation."""
    snap=snapshot(root,cfg); tasks=[]; deps=sorted(cfg.get('dependencies',[])); all_paths=sorted(snap['files'])
    def task(a,p,options=None,inputs=None,advisory=False):
        tasks.append({'id':a+':'+p,'adapter':a,'artifact':p,'inputs':sorted(set(inputs if inputs is not None else [p]+deps)),'options':options or {},'advisory':advisory})
    # Scan declared dependencies for integrity via snapshot, not as deliverable text.
    for p in cfg['artifacts']:
        ext=Path(p).suffix.lower()
        if ext in TEXT:task('text-hints',p,advisory=True)
        if ext in TEXT:task('plain-text',p,{'require_final_newline':cfg.get('require_final_newline',False) if ext=='.txt' else False})
        if ext=='.py':task('python-syntax',p)
        if ext in ('.js','.mjs','.cjs'):task('javascript-syntax',p)
        if ext=='.json':task('json-syntax',p)
        if ext=='.png':task('png-structure',p)
        if ext=='.wav':task('wav-structure',p)
        if ext in ('.docx','.pptx','.xlsx'):task('office-container',p)
        if ext in VIDEO:
            task('media-metadata',p,{**cfg.get('video',{}),'media_manifest':cfg.get('media_manifest')},[p]+deps+([cfg['media_manifest']] if cfg.get('media_manifest') else []))
            if cfg.get('phase','final')=='final':task('media-decode',p,cfg.get('video',{}))
    if cfg.get('media_manifest'):
        kind=next(n for n in profile_names(cfg) if n in ('asset-media','evidence-media'))
        task('media-preflight',cfg['media_manifest'],{'profile':kind,'bound_paths':all_paths},all_paths)
    tasks.sort(key=lambda t:t['id'])
    return {'snapshot':snap,'snapshot_id':digest(snap),'tasks':tasks,'coverage':coverage_report(cfg,tasks),'manual_gates':required_gates(cfg,tasks),'notice':'Checks cover their stated scope only. Unsupported artifact types receive a separate evidence gate. No upstream tool is activated.'}


def execute(root,task):
    started=time.perf_counter()
    try:
        findings=ADAPTERS[task['adapter']](root,task['artifact'],task['options'])
        status='FAIL' if any(f['severity']=='error' for f in findings) else 'REVIEW' if findings else 'PASS'
        return {'status':status,'findings':findings,'elapsed_ms':round((time.perf_counter()-started)*1000,3)}
    except (OSError,ValueError,KeyError,TypeError,AttributeError,RuntimeError,subprocess.SubprocessError,OverflowError) as e:
        return {'status':'NOT_TESTED','findings':[], 'error':f'{type(e).__name__}: {e}'[:600],'elapsed_ms':round((time.perf_counter()-started)*1000,3)}


def run(root,cfg,cache=None,jobs=4,refresh=False):
    if not 1<=jobs<=16:raise ValueError('jobs must be in 1..16')
    root=Path(root).resolve(); p=plan(root,cfg); env=runtime_id(p['tasks']); hits=0; results=[]; misses=[]; db=None
    if cache:
        cache=Path(cache).resolve()
        if cache in {inside(root,f) for f in p['snapshot']['files']}:raise ValueError('cache path overlaps protected project input')
        cache.parent.mkdir(parents=True,exist_ok=True);db=sqlite3.connect(cache,timeout=15)
        db.execute('PRAGMA journal_mode=WAL');db.execute('CREATE TABLE IF NOT EXISTS checks (key TEXT PRIMARY KEY, result TEXT NOT NULL)');db.commit()
    try:
        for task in p['tasks']:
            key=digest({'task':task,'hashes':{f:p['snapshot']['files'][f] for f in task['inputs']},'engine':p['snapshot']['engine'],'profile':p['snapshot']['profile_sha256'],'env':env})
            row=db.execute('SELECT result FROM checks WHERE key=?',(key,)).fetchone() if db and not refresh else None
            if row:
                hits+=1;results.append({'task':task,'cache_key':key,'cached':True,**json.loads(row[0])})
            else:misses.append((task,key))
        with ThreadPoolExecutor(max_workers=jobs) as pool:
            for (task,key),result in zip(misses,pool.map(lambda pair:execute(root,pair[0]),misses)):
                results.append({'task':task,'cache_key':key,'cached':False,**result})
        # Never save results when any input changed during execution.
        if snapshot(root,cfg)!=p['snapshot']:raise ValueError('inputs changed during checks; rerun')
        if db:
            with db:
                for r in results:
                    if not r['cached'] and r['status']!='NOT_TESTED':
                        payload={k:v for k,v in r.items() if k not in ('task','cached','cache_key')}
                        db.execute('INSERT OR REPLACE INTO checks VALUES(?,?)',(r['cache_key'],json.dumps(payload,sort_keys=True)))
        results.sort(key=lambda r:r['task']['id'])
        coverage=coverage_report(cfg,p['tasks'],results);status,blockers=result_status(results,coverage)
        return {'schema':1,'snapshot':p['snapshot'],'snapshot_id':p['snapshot_id'],'environment':env,'results':results,'cache_hits':hits,'executed':len(misses),'blockers':blockers,'status':status,'manual_gates':p['manual_gates'],'coverage':coverage,'coverage_digest':digest(coverage),'verification_gaps':[{'artifact':c['artifact'],**g} for c in coverage for g in c['verification_gaps']]}
    finally:
        if db:db.close()


def compile_context(cfg,budget=5000):
    """Conservative compiler: exact deduplication, mandatory rules preserved or fail."""
    if not 200<=budget<=100000:raise ValueError('character budget out of range')
    names=profile_names(cfg)
    lines=['Slopward quality contract for '+', '.join(names)+'.','Project instructions (preserve intentional style and scope):']; seen=set(); excluded=[]
    for i,s in enumerate(cfg.get('instructions',[])):
        normalized=' '.join(s.split())
        if normalized in seen:excluded.append({'id':f'project-{i}','reason':'exact normalized duplicate'});continue
        seen.add(normalized);lines.append('- '+s)
    constraints=cfg.get('constraints',{})
    for k,v in sorted(constraints.items()):lines.append(f'- Project constraint {k}: {v}')
    lines.append('Required quality reviews (do not invent evidence):')
    for g in gate_definitions(cfg):lines.append(f"- {g['id']}: {g['requirement']}")
    lines.append('If instructions conflict with quality requirements, report the conflict; never silently waive required checks. Do not install unqualified upstream tools.')
    content='\n'.join(lines)+'\n'
    if len(content)>budget:raise ValueError(f'mandatory context requires {len(content)} characters; budget {budget}; increase budget or revise project instructions')
    groups={}
    for r in cfg.get('optional_rules',[]):
        if not set(names)&set(r['profiles']) and 'universal' not in r['profiles']:excluded.append({'id':r['id'],'reason':'out of scope'});continue
        groups.setdefault(r['key'],[]).append(r)
    selected=[]
    for key,group in sorted(groups.items()):
        values={r['value'] for r in group}
        if key in constraints:
            for r in group:excluded.append({'id':r['id'],'reason':'project constraint takes precedence'})
            continue
        if len(values)>1:
            for r in group:excluded.append({'id':r['id'],'reason':'conflicting optional values; omitted pending clarification'})
            continue
        for r in sorted(group,key=lambda x:x['id']):
            if ' '.join(r['text'].split()) in seen:excluded.append({'id':r['id'],'reason':'duplicate text'});continue
            entry=f"- Optional {r['id']}: {r['text']}\n"
            if len(content)+len(entry)>budget:excluded.append({'id':r['id'],'reason':'context budget exceeded'});continue
            content+=entry;seen.add(' '.join(r['text'].split()));selected.append(r['id'])
    return {'context':content,'characters':len(content),'budget':budget,'excluded':excluded,'selected_optional_rules':selected,'selected_profile':names[0] if len(names)==1 else None,'selected_profiles':names,'notice':'Character budget, not tokenizer count. Explicit structured conflicts only; free-text semantic conflicts require human review. Artifact coverage gaps remain in the run report.'}
