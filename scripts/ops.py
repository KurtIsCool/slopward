"""Snapshot-bound review, conservative repair proposals, and regression evidence."""
import copy
import os
import stat
from pathlib import Path
import tempfile
from engine import (snapshot, plan, run, execute, normalize_path, profile_names,
                    coverage_report, result_status)
from quality import inside, sha, ref, STATUSES
from registry import digest


def verify_report(root,cfg,report):
    p=plan(root,cfg)
    if report.get('schema')!=1 or report.get('snapshot')!=p['snapshot'] or report.get('snapshot_id')!=p['snapshot_id']:
        raise ValueError('stale or invalid run report')
    results=report.get('results',[])
    if [r.get('task') for r in results]!=p['tasks']:raise ValueError('missing, changed or duplicate task results')
    if report.get('manual_gates')!=p['manual_gates']:raise ValueError('manual gate definitions changed')
    if any(r.get('status') not in ('PASS','FAIL','REVIEW','NOT_TESTED') for r in results):raise ValueError('invalid result status')
    if any(not r['task']['advisory'] and r['status']!='PASS' for r in results):raise ValueError('required automated check did not pass')
    coverage=coverage_report(cfg,p['tasks'],results)
    gaps=[{'artifact':c['artifact'],**g} for c in coverage for g in c['verification_gaps']]
    if report.get('coverage')!=coverage or report.get('coverage_digest')!=digest(coverage) or report.get('verification_gaps')!=gaps:
        raise ValueError('coverage or verification gaps changed')
    expected_status,blockers=result_status(results,coverage)
    if blockers or report.get('blockers')!=blockers or report.get('status')!=expected_status:
        raise ValueError('blocked or inconsistent automated report')
    return digest(report)


def initialize_review(root,cfg):
    p=plan(root,cfg)
    return {'schema':2,'profiles':profile_names(cfg),
            'profile_hashes':p['snapshot']['profile_hashes'],
            'artifacts':[ref(root,a) for a in cfg['artifacts']],
            'gates':[{**g,'status':'NOT_TESTED','reviewer':'','reason':'','evidence':[]} for g in p['manual_gates']]}


def release_init(root,cfg,report):
    if cfg.get('phase','final')!='final':raise ValueError('preflight/preview cannot receive final release sign-off')
    binding=verify_report(root,cfg,report)
    return {'schema':3,'run_digest':binding,'snapshot_id':report['snapshot_id'],
            'review':initialize_review(root,cfg)}


def binding_check(root,cfg,report,review):
    if review.get('schema')!=3 or review.get('run_digest')!=verify_report(root,cfg,report) or review.get('snapshot_id')!=report.get('snapshot_id'):
        raise ValueError('release review is not bound to this exact run; regenerate v5 review manifests')
    expected=initialize_review(root,cfg);actual=review['review']
    if any(actual.get(k)!=expected[k] for k in ('schema','profiles','profile_hashes','artifacts')):
        raise ValueError('release artifact list or profiles changed')
    # Immutable gate definitions include composite identities and uncovered-artifact scope.
    immutable=lambda g:{k:v for k,v in g.items() if k not in ('status','reviewer','reason','evidence','binding')}
    if [immutable(g) for g in actual.get('gates',[])]!=[immutable(g) for g in expected['gates']]:
        raise ValueError('release gates were removed, duplicated, reordered, or changed')


def release_record(root,cfg,report,review,gate,status,reviewer,reason,evidence):
    binding_check(root,cfg,report,review)
    if status not in STATUSES:raise ValueError('invalid status')
    if not isinstance(reviewer,str) or not isinstance(reason,str):raise ValueError('reviewer and reason must be strings')
    if status!='NOT_TESTED' and (not reviewer.strip() or not reason.strip()):raise ValueError('reviewer and explanation required')
    if not isinstance(evidence,list) or any(not isinstance(p,str) for p in evidence):raise ValueError('evidence must be a path list')
    if status=='PASS' and not evidence:raise ValueError('PASS requires separate nonempty evidence')
    result=copy.deepcopy(review)
    g=next((g for g in result['review']['gates'] if g['id']==gate),None)
    if g is None:raise ValueError('unknown gate')
    if status=='NA' and not g.get('allow_na',False):raise ValueError('gate may not be waived')
    # A deliverable cannot serve as its own review. Hashes establish identity, not truth.
    if status=='PASS' and any(normalize_path(root,p) in cfg['artifacts']+cfg.get('dependencies',[]) for p in evidence):
        raise ValueError('review evidence must be separate from bound input files')
    g.update(status=status,reviewer=reviewer,reason=reason,evidence=[ref(root,p) for p in evidence])
    g['binding']=digest({'run':result['run_digest'],'snapshot':result['snapshot_id'],
                         'gate':{k:v for k,v in g.items() if k!='binding'}})
    return result


def review_problems(review,root):
    problems=[]
    for g in review['review']['gates']:
        gid=g['id'];status=g.get('status')
        if status not in STATUSES:problems.append(gid+': invalid status')
        if status in ('FAIL','NOT_TESTED'):problems.append(gid+': '+status)
        if status=='NA' and not g.get('allow_na',False):problems.append(gid+': unauthorized waiver')
        if status in ('PASS','NA') and (not str(g.get('reviewer','')).strip() or not str(g.get('reason','')).strip()):
            problems.append(gid+': missing reviewer or explanation')
        if status=='PASS' and not g.get('evidence'):problems.append(gid+': no evidence')
        for e in g.get('evidence',[]):
            try:
                if ref(root,e['path'])['sha256']!=e['sha256']:problems.append(gid+': changed evidence '+e['path'])
            except (OSError,ValueError,KeyError,TypeError) as exc:problems.append(gid+': '+str(exc))
        expected=digest({'run':review['run_digest'],'snapshot':review['snapshot_id'],
                         'gate':{k:v for k,v in g.items() if k!='binding'}})
        if g.get('binding')!=expected:problems.append(gid+': missing/changed attestation binding')
    return problems


def release_check(root,cfg,report,review,jobs=4):
    binding_check(root,cfg,report,review)
    problems=review_problems(review,root)
    # No cached result or self-consistent edited report can suppress a failing check.
    fresh=run(root,cfg,cache=None,jobs=jobs,refresh=True)
    semantic=lambda rows:[(r['task']['id'],r['status'],r['findings']) for r in rows]
    if fresh['blockers'] or semantic(fresh['results'])!=semantic(report['results']):
        problems.append('fresh automated results failed or differ from reviewed run')
    if fresh['environment']!=report.get('environment'):problems.append('execution environment changed; create fresh review')
    if fresh['coverage']!=report['coverage']:problems.append('coverage changed; create fresh review')
    return {'status':'BLOCKED' if problems else 'RECORDED_RELEASE_GATES_SATISFIED',
            'problems':problems,'snapshot_id':report['snapshot_id'],
            'automated_status':fresh['status'],'coverage':fresh['coverage'],
            'notice':'Recorded gates and file integrity verified; built-in checks rerun. Uncovered dimensions remain unverified by automation. Human attestations are unsigned and cannot authenticate review truth or creative quality.'}


def repair_proposal(root,cfg,artifact,output):
    """Append one LF under explicit policy; preserve original bytes and never apply."""
    root=Path(root).resolve();normalize_path(root,artifact)
    if artifact not in cfg['artifacts'] or Path(artifact).suffix.lower()!='.txt' or not cfg.get('require_final_newline'):
        raise ValueError('only plain-text final newline under explicit project policy is repairable')
    initial=snapshot(root,cfg);src=inside(root,artifact);data=src.read_bytes();data.decode('utf-8')
    if not data or data.endswith(b'\n'):raise ValueError('no supported repair required')
    before=sha(src);output=Path(output).resolve()
    if output==src or output.exists():raise ValueError('repair output must be a new file; original remains untouched')
    output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        t=Path(tmp);(t/'proposed.txt').write_bytes(data+b'\n')
        def inspect(p):
            return [execute(p,{'adapter':a,'artifact':'proposed.txt','options':{'require_final_newline':True}}) for a in ('plain-text','text-hints')]
        after=inspect(t);(t/'proposed.txt').write_bytes(data);before_results=inspect(t)
        if before_results[0]['status']!='FAIL' or after[0]['status']!='PASS' or after[1]['findings']!=before_results[1]['findings']:
            raise ValueError('repair did not preserve diagnostics')
    if snapshot(root,cfg)!=initial:raise ValueError('bound inputs changed during proposal')
    with output.open('xb') as f:f.write(data+b'\n')
    return {'status':'PROPOSED_NOT_APPLIED','source':artifact,'source_sha256':before,
            'snapshot_id':digest(initial),'proposal':str(output),'proposal_sha256':sha(output),
            'change':'append exactly one LF byte',
            'invariants':{'original_bytes_preserved':output.read_bytes()==data+b'\n','original_unchanged':sha(src)==before},
            'before_checks':before_results,'after_checks':after,
            'verified':'local plain-text rule passes, advisory findings unchanged, all original bytes preserved',
            'not_tested':['semantic accuracy','voice','acceptance criteria outside the newline policy'],
            'notice':'Review before replacement and compare the source hash again. Full project checks and release attestations must be rerun after applying.'}


def _proposal_path(value):
    """Allow expanded Windows short directory names, not symlinks or traversal."""
    path = Path(value)
    error = 'use a canonical proposal path without symlink aliases or parent traversal'
    if '..' in path.parts:
        raise ValueError(error)
    path = path.absolute()
    resolved = path.resolve()
    if path == resolved:
        return resolved
    # Windows TEMP may use an 8.3 spelling for a parent directory. Resolve
    # only that difference; never treat a reparse point as a plain directory.
    if (os.name != 'nt' or path.name != resolved.name or
            len(path.parts) != len(resolved.parts)):
        raise ValueError(error)
    for lexical, real in zip((path, *path.parents), (resolved, *resolved.parents)):
        if lexical.lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise ValueError(error)
        if lexical.name.casefold() != real.name.casefold():
            if '~' not in lexical.name or not lexical.samefile(real):
                raise ValueError(error)
    return resolved


def assess_proposal(root,cfg,artifact,proposal):
    """Compare an externally produced edit in a temporary copy, without applying it.

    This catches only regressions within built-in check coverage. It is not an
    AI critic, meaning-preservation proof, behavior test, or an approval gate.
    """
    root=Path(root).resolve();normalize_path(root,artifact)
    if artifact not in cfg['artifacts']:raise ValueError('proposal target must be a declared artifact')
    proposal=_proposal_path(proposal);source=inside(root,artifact)
    if not proposal.is_file() or proposal==source:raise ValueError('proposal must be a separate existing file')
    paths=sorted(cfg['artifacts']+cfg.get('dependencies',[]))
    for p in paths:normalize_path(root,p)
    if proposal.stat().st_size>64*1024*1024 or sum(inside(root,p).stat().st_size for p in paths)>256*1024*1024:
        raise ValueError('proposal comparison exceeds bounded staging limit (64 MiB proposal / 256 MiB project)')
    initial=snapshot(root,cfg);proposal_hash=sha(proposal)
    paths=initial['files']
    before=run(root,cfg,cache=None)
    with tempfile.TemporaryDirectory(prefix='slopward-repair-') as tmp:
        staged=Path(tmp)
        def bounded_copy(src,dst,limit):
            dst.parent.mkdir(parents=True,exist_ok=True);size=0
            with src.open('rb') as inp,dst.open('wb') as out:
                while True:
                    chunk=inp.read(1024*1024)
                    if not chunk:break
                    size+=len(chunk)
                    if size>limit:raise ValueError('input grew beyond bounded staging limit')
                    out.write(chunk)
            return size
        remaining=256*1024*1024
        for p in paths:
            dst=staged/p;remaining-=bounded_copy(inside(root,p),dst,remaining)
            if sha(dst)!=initial['files'][p]:raise ValueError('bound input changed during staging')
        bounded_copy(proposal,staged/artifact,64*1024*1024)
        if sha(staged/artifact)!=proposal_hash:raise ValueError('proposal changed during staging')
        after=run(staged,cfg,cache=None)
    if snapshot(root,cfg)!=initial or sha(proposal)!=proposal_hash:
        raise ValueError('source, dependencies, or proposal changed during comparison')
    old={r['task']['id']:r for r in before['results']};new={r['task']['id']:r for r in after['results']}
    regressed=[tid for tid,r in old.items() if not r['task']['advisory'] and r['status']=='PASS' and new[tid]['status']!='PASS']
    def findings(report):
        return {digest({'task':r['task']['id'],'finding':f}):{'task':r['task']['id'],**f} for r in report['results'] for f in r['findings']}
    bf,af=findings(before),findings(after)
    old_coverage={c['artifact']:set(c['checked_dimensions']) for c in before['coverage']}
    coverage_loss=[{'artifact':c['artifact'],'lost_dimensions':sorted(old_coverage[c['artifact']]-set(c['checked_dimensions']))} for c in after['coverage'] if old_coverage[c['artifact']]-set(c['checked_dimensions'])]
    unresolved=list(after['blockers'])
    return {'status':'PROPOSAL_REGRESSION' if regressed or coverage_loss else 'PROPOSAL_REQUIRES_REVIEW',
            'source':artifact,'source_sha256':initial['files'][artifact],
            'proposal':str(proposal),'proposal_sha256':proposal_hash,
            'snapshot_id':digest(initial),'original_unchanged':sha(source)==initial['files'][artifact],
            'regressed_checks':regressed,'coverage_loss':coverage_loss,'unresolved_blockers':unresolved,
            'new_findings':[af[k] for k in sorted(af.keys()-bf.keys())],
            'resolved_findings':[bf[k] for k in sorted(bf.keys()-af.keys())],
            'before_status':before['status'],'after_status':after['status'],
            'before_coverage':before['coverage'],'after_coverage':after['coverage'],
            'manual_checks_required':['Preserve facts, meaning, voice, and user constraints.',
                                      'Test actual behavior and domain-specific acceptance criteria.',
                                      'Review every introduced finding and remaining blocker.'],
            'notice':'Only built-in check results were compared. No edits were applied. Absence of measured regressions is not proof of improvement; unsupported dimensions remain NOT_TESTED.'}
