"""Advisory portfolio selection within explicitly comparable evidence cohorts."""
import re
from qualification import validate_review
from quality import profile, inside, sha
from adapters import load
from registry import digest


HEX64=re.compile(r'[a-f0-9]{64}')


def comparison_identity(report):
    """Missing study identity is unknown, never an implied match."""
    corpus=report.get('corpus_sha256');split=report.get('split');protocol=report.get('protocol_sha256')
    if not HEX64.fullmatch(str(corpus or '')) or not HEX64.fullmatch(str(protocol or '')) or not isinstance(split,str) or not split.strip():
        return None
    identity={'corpus_sha256':corpus,'split':split,'protocol_sha256':protocol}
    # When a study explicitly distinguishes context, keep that distinction.
    if report.get('evaluation_context_sha256') is not None:
        context=report['evaluation_context_sha256']
        if not HEX64.fullmatch(str(context)):return None
        identity['evaluation_context_sha256']=context
    return identity


def route(rows, domain, evidence_root, max_tools=3, max_context=6000, max_runtime_ms=10000, cohort=None):
    profile(domain)
    if not 1<=max_tools<=20 or not 0<=max_context<=1000000 or not 0<=max_runtime_ms<=10000000:
        raise ValueError('invalid routing budgets')
    if cohort is not None and (not isinstance(cohort,str) or not HEX64.fullmatch(cohort)):
        raise ValueError('cohort must be an exact cohort SHA-256 returned by route')
    selected=[];excluded=[];eligible=[];used_roles=set();ctx=runtime=0;seen=set()
    for r in rows:
        def exclude(reason):excluded.append({'repo':r.get('repo'),'reason':reason})
        if domain not in r.get('domains',[]):exclude('outside requested domain');continue
        if r.get('state')!='approved':exclude('not approved; inspection is not evaluation');continue
        try:
            validate_review(r);b=r['benchmark'];file=inside(evidence_root,b['report_file']);rep=load(file)
            if sha(file)!=b['report_sha256'] or rep.get('subject')!={'repo':r['repo'],'commit':r['commit']} or rep.get('metrics')!=b['metrics'] or rep.get('corpus_sha256')!=b['corpus_sha256'] or rep.get('baseline_comparison')!=b.get('baseline_comparison'):
                raise ValueError('stale benchmark')
            for x in r['review_evidence']:
                if sha(inside(evidence_root,x['path']))!=x['sha256']:raise ValueError('stale review')
            cost=r.get('measured_cost',{});c=cost.get('context_chars');t=cost.get('runtime_ms');role=r.get('role')
            if not isinstance(role,str) or not role.strip() or type(c)!=int or type(t)!=int or min(c,t)<0:
                raise ValueError('role and measured costs required')
            if not isinstance(r.get('conflicts',[]),list) or any(not isinstance(x,str) for x in r.get('conflicts',[])):
                raise ValueError('invalid conflicts')
            identity_key=(str(r['github_id']),r['repo'].lower())
            if identity_key in seen:raise ValueError('duplicate qualified record')
            seen.add(identity_key)
            identity=comparison_identity(rep)
            cohort_id=digest(identity) if identity else digest({'unranked_repo':r['repo'],'commit':r['commit'],'report':b['report_sha256']})
            eligible.append({'row':r,'context':c,'runtime':t,'identity':identity,'cohort_id':cohort_id})
        except (ValueError,OSError,TypeError,KeyError,AttributeError) as e:exclude(str(e))
    cohorts={}
    for item in eligible:
        cid=item['cohort_id']
        cohorts.setdefault(cid,{'id':cid,'comparison_identity':item['identity'],
                                'comparable_identity_available':item['identity'] is not None,'repositories':[]})['repositories'].append(item['row']['repo'])
    cohort_rows=[cohorts[k] for k in sorted(cohorts)]
    unranked=[{'repo':x['row']['repo'],'commit':x['row']['commit'],'cohort_id':x['cohort_id'],
               'comparison_identity':x['identity'],'role':x['row']['role'],
               'context_chars':x['context'],'runtime_ms':x['runtime']} for x in sorted(eligible,key=lambda x:x['row']['repo'].lower())]
    if cohort is not None:
        if cohort not in cohorts:raise ValueError('unknown cohort; use a returned cohort id')
        for x in eligible:
            if x['cohort_id']!=cohort:excluded.append({'repo':x['row']['repo'],'reason':'outside explicitly selected comparison cohort'})
        eligible=[x for x in eligible if x['cohort_id']==cohort]
    elif len(cohorts)>1:
        return {'status':'NEEDS_COMPARABLE_EVIDENCE','domain':domain,'selected':[],
                'unranked':unranked,'cohorts':cohort_rows,'excluded':excluded,
                'budget_used':{'context_chars':0,'runtime_ms':0,'tools':0},
                'notice':'Metrics from different or unspecified corpus/split/protocol identities are not ranked. Unranked display is alphabetical. Evaluate on one shared protocol or explicitly select a cohort. No tools are installed or activated.'}
    # One candidate is a compatibility/budget decision, not an efficacy ranking.
    comparable=len(eligible)>1
    ordered=sorted(eligible,key=lambda x:(-x['row']['benchmark']['metrics']['recall'],
                                         x['row']['benchmark']['metrics']['clean_case_false_alarm_rate'],
                                         x['context'],x['runtime'],x['row']['repo'].lower())) if comparable else eligible
    for item in ordered:
        r=item['row'];c=item['context'];t=item['runtime'];metrics=r['benchmark']['metrics']
        conflicts={x.lower() for x in r.get('conflicts',[])}
        if r['role'] in used_roles:reason='redundant role'
        elif any(x['repo'].lower() in conflicts or r['repo'].lower() in {y.lower() for y in x.get('conflicts',[])} for x in selected):reason='declared tool conflict'
        elif len(selected)>=max_tools or ctx+c>max_context or runtime+t>max_runtime_ms:reason='budget exceeded'
        else:
            selected.append({'repo':r['repo'],'commit':r['commit'],'role':r['role'],
                             'conflicts':r.get('conflicts',[]),'cohort_id':item['cohort_id'],
                             'benchmark_report_sha256':r['benchmark']['report_sha256'],
                             'recall':metrics['recall'],'clean_false_alarm_rate':metrics['clean_case_false_alarm_rate'],
                             'context_chars':c,'runtime_ms':t})
            ctx+=c;runtime+=t;used_roles.add(r['role']);continue
        excluded.append({'repo':r['repo'],'reason':reason})
    return {'status':'ADVISORY_SHORTLIST' if selected else 'NO_ELIGIBLE_TOOLS_WITHIN_BUDGET',
            'domain':domain,'selected':selected,'unranked':unranked,'cohorts':cohort_rows,
            'comparison':'SHARED_EVIDENCE_COHORT' if comparable else 'SINGLE_CANDIDATE_NOT_RANKED' if eligible else 'NO_ELIGIBLE_CANDIDATE',
            'excluded':excluded,'budget_used':{'context_chars':ctx,'runtime_ms':runtime,'tools':len(selected)},
            'notice':'Only a shared explicit corpus/split/protocol identity permits metric ordering. Recorded costs and human approvals remain attestations. A cohort match does not establish statistical superiority. No automatic installation or activation.'}
