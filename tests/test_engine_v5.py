"""Regression tests for honest coverage, composition, safe parsing, and repair evidence."""
import copy
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from adapters import strict_json
from engine import config,plan,run,compile_context,gate_definitions,snapshot
from ops import release_init,release_record,release_check,verify_report,assess_proposal
from quality import sha
from routing import route


class CoverageTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
    def tearDown(self):self.tmp.cleanup()
    def write(self,name,value):
        p=self.root/name;p.parent.mkdir(parents=True,exist_ok=True)
        p.write_bytes(value) if isinstance(value,bytes) else p.write_text(value,encoding='utf-8')
        return p
    def cfg(self,artifacts,**extras):
        data={'schema':1,'profile':'code','artifacts':artifacts,**extras}
        if 'profiles' in extras:data.pop('profile')
        return config(self.root,self.write('slopward.project.json',json.dumps(data)))
    def complete(self,cfg,report):
        review=release_init(self.root,cfg,report);self.write('review.txt','Synthetic test attestation, not a real product review.')
        for g in review['review']['gates']:
            review=release_record(self.root,cfg,report,review,g['id'],'PASS','fixture','Fixture checks',['review.txt'])
        return review

    def test_unknown_type_is_explicitly_unverified(self):
        self.write('answer.ts','const n: number = ;')
        cfg=self.cfg(['answer.ts']);r=run(self.root,cfg)
        self.assertEqual(r['status'],'NEEDS_VERIFICATION');self.assertEqual(r['results'],[])
        self.assertEqual(r['coverage'][0]['coverage_status'],'NO_AUTOMATED_CHECK')
        self.assertEqual(r['coverage'][0]['checked_dimensions'],[])
        self.assertTrue(any(g['id'].startswith('coverage:') for g in r['manual_gates']))

    def test_mixed_supported_and_unknown_does_not_hide_gap(self):
        self.write('readme.txt','Done.\n');self.write('service.rs','invalid Rust')
        r=run(self.root,self.cfg(['readme.txt','service.rs']))
        self.assertEqual(r['status'],'NEEDS_VERIFICATION');self.assertEqual(len(r['results']),2)
        self.assertEqual(r['coverage'][1]['coverage_status'],'NO_AUTOMATED_CHECK')

    def test_syntax_pass_does_not_claim_behavior(self):
        self.write('math.py','def add(a,b):\n    return a-b\n')
        r=run(self.root,self.cfg(['math.py']))
        self.assertEqual(r['results'][0]['status'],'PASS')
        self.assertEqual(r['coverage'][0]['checked_dimensions'],['syntax'])
        self.assertIn({'dimension':'behavior','status':'NOT_TESTED','reason':'No project behavior tests were executed.'},r['coverage'][0]['verification_gaps'])

    def test_prose_pass_does_not_claim_fact_check(self):
        self.write('answer.txt','The moon is made of cheese.\n')
        r=run(self.root,self.cfg(['answer.txt'],profile='writing'))
        self.assertEqual(r['status'],'CHECKS_COMPLETE_MANUAL_REVIEW_REQUIRED')
        self.assertTrue(any(g['dimension']=='factual-support' and g['status']=='NOT_TESTED' for g in r['verification_gaps']))

    def test_coverage_tamper_rejected_even_with_same_snapshot(self):
        self.write('answer.txt','Finished text.\n');cfg=self.cfg(['answer.txt'],profile='writing');r=run(self.root,cfg)
        r['coverage'][0]['verification_gaps']=[]
        with self.assertRaisesRegex(ValueError,'coverage'):verify_report(self.root,cfg,r)

    def test_unsupported_release_retains_automation_gap(self):
        self.write('design.svg','<svg/>');cfg=self.cfg(['design.svg'],profile='universal');r=run(self.root,cfg)
        review=release_init(self.root,cfg,r)
        self.assertEqual(release_check(self.root,cfg,r,review)['status'],'BLOCKED')
        gate=next(g['id'] for g in review['review']['gates'] if g['id'].startswith('coverage:'))
        with self.assertRaisesRegex(ValueError,'waived'):
            release_record(self.root,cfg,r,review,gate,'NA','fixture','Skip unsupported',[])
        completed=self.complete(cfg,r);result=release_check(self.root,cfg,r,completed)
        self.assertEqual(result['status'],'RECORDED_RELEASE_GATES_SATISFIED')
        self.assertEqual(result['automated_status'],'NEEDS_VERIFICATION')
        self.assertEqual(result['coverage'][0]['checked_dimensions'],[])

    def test_composite_profiles_merge_shared_requirements(self):
        self.write('essay.txt','Finished.\n');cfg=self.cfg(['essay.txt'],profiles=['writing','research'])
        gates=gate_definitions(cfg)
        self.assertEqual(len(gates),13)
        self.assertEqual(len([g for g in gates if g['id'].startswith('shared:')]),5)
        self.assertIn('writing:voice',{g['id'] for g in gates})
        self.assertIn('research:sources',{g['id'] for g in gates})
        r=run(self.root,cfg);self.assertEqual(set(r['snapshot']['profile_hashes']),{'writing','research'})
        m=self.complete(cfg,r)
        self.assertEqual(release_check(self.root,cfg,r,m)['status'],'RECORDED_RELEASE_GATES_SATISFIED')
        m['review']['profiles']=['writing']
        with self.assertRaises(ValueError):release_check(self.root,cfg,r,m)

    def test_composition_cannot_silently_drop_or_duplicate_profile(self):
        self.write('a.txt','Text\n')
        for data in ({'profile':'writing','profiles':['research']},{'profiles':[]},{'profiles':['writing','writing']}):
            full={'schema':1,'artifacts':['a.txt'],**data}
            with self.subTest(data=data),self.assertRaises(ValueError):
                config(self.root,self.write('slopward.project.json',json.dumps(full)))

    def test_composite_context_includes_each_matching_module_once(self):
        self.write('a.txt','Text\n')
        rules=[{'id':'research-rule','key':'facts','value':'evidence','text':'Bind claims to source passages.','profiles':['research']},
               {'id':'foreign','key':'camera','value':'fixed','text':'Fix camera angle.','profiles':['animation']}]
        cfg=self.cfg(['a.txt'],profiles=['writing','research'],optional_rules=rules)
        c=compile_context(cfg,budget=10000)
        self.assertEqual(c['selected_profiles'],['writing','research'])
        self.assertEqual(c['selected_optional_rules'],['research-rule'])
        self.assertEqual(c['context'].count('shared:brief:'),1)

    def test_secondary_profile_hash_invalidates_cache_and_release(self):
        self.write('a.txt','Finished.\n');cfg=self.cfg(['a.txt'],profiles=['writing','research']);cache=self.root/'cache.sqlite'
        original=run(self.root,cfg,cache=cache);review=self.complete(cfg,original)
        def changed(path):return 'a'*64 if Path(path).name=='research.json' else sha(path)
        with patch('engine.sha',side_effect=changed):
            updated=run(self.root,cfg,cache=cache)
            self.assertEqual(updated['executed'],2);self.assertEqual(updated['cache_hits'],0)
            with self.assertRaises(ValueError):release_check(self.root,cfg,original,review)

    def test_nonfinite_exponents_rejected(self):
        for value in ('{"x":1e999}','{"x":-1e999}','{"x":NaN}','{"x":Infinity}'):
            with self.subTest(value=value),self.assertRaises(ValueError):strict_json(value)
        self.assertEqual(strict_json('{"x":1.5}')['x'],1.5)

    def test_whitespace_only_text_is_empty(self):
        self.write('empty.txt',' \t\n');r=run(self.root,self.cfg(['empty.txt'],profile='writing'))
        self.assertEqual(r['status'],'BLOCKED')
        self.assertIn('empty-text',{f['code'] for x in r['results'] for f in x['findings']})

    def test_proposal_cannot_regress_syntax_or_touch_original(self):
        source=self.write('answer.py','def add(a,b):\n    return a+b\n');candidate=self.write('candidate.py','def add(:\n')
        cfg=self.cfg(['answer.py']);old=source.read_bytes()
        result=assess_proposal(self.root,cfg,'answer.py',candidate)
        self.assertEqual(result['status'],'PROPOSAL_REGRESSION')
        self.assertEqual(result['regressed_checks'],['python-syntax:answer.py'])
        self.assertEqual(source.read_bytes(),old);self.assertTrue(result['original_unchanged'])

    def test_proposal_preserves_semantic_review_requirement(self):
        source=self.write('answer.py','def add(a,b):\n    return a+b\n');candidate=self.write('candidate.py','def add(a,b):\n    return a-b\n')
        result=assess_proposal(self.root,self.cfg(['answer.py']),'answer.py',candidate)
        self.assertEqual(result['status'],'PROPOSAL_REQUIRES_REVIEW')
        self.assertEqual(result['regressed_checks'],[])
        self.assertTrue(result['manual_checks_required'])
        self.assertIn('behavior',{g['dimension'] for g in result['after_coverage'][0]['verification_gaps']})
        self.assertIn('a+b',source.read_text())

    def test_proposal_coverage_loss_is_a_regression(self):
        self.write('answer.md','An intentional TODO quoted in an essay.\n');candidate=self.write('bad.md',b'\xff')
        result=assess_proposal(self.root,self.cfg(['answer.md'],profile='writing'),'answer.md',candidate)
        self.assertEqual(result['status'],'PROPOSAL_REGRESSION')
        self.assertEqual(result['coverage_loss'],[{'artifact':'answer.md','lost_dimensions':['text-hints','text-integrity']}])

    def test_proposal_rejects_alias_and_oversized_input(self):
        self.write('answer.py','x=1\n');candidate=self.write('candidate.py','x=2\n');cfg=self.cfg(['answer.py'])
        alias=self.root/'alias.py'
        try:alias.symlink_to(candidate)
        except OSError:self.skipTest('symlinks unavailable')
        with self.assertRaisesRegex(ValueError,'canonical'):assess_proposal(self.root,cfg,'answer.py',alias)
        with candidate.open('wb') as f:f.truncate(64*1024*1024+1)
        with self.assertRaisesRegex(ValueError,'staging limit'):assess_proposal(self.root,cfg,'answer.py',candidate)

    def test_proposal_rejects_parent_traversal(self):
        self.write('answer.py','x=1\n')
        self.write('candidate.py','x=2\n')
        (self.root/'child').mkdir()
        with self.assertRaisesRegex(ValueError,'canonical'):
            assess_proposal(self.root,self.cfg(['answer.py']),'answer.py',
                            self.root/'child'/'..'/'candidate.py')

    def test_proposal_detects_mutation_during_before_check(self):
        self.write('answer.py','x=1\n');candidate=self.write('candidate.py','x=2\n');cfg=self.cfg(['answer.py'])
        real_run=run
        def mutate(root,cfg,**kwargs):
            result=real_run(root,cfg,**kwargs)
            candidate.write_text('x=3\n')
            return result
        with patch('ops.run',side_effect=mutate),self.assertRaisesRegex(ValueError,'proposal changed'):
            assess_proposal(self.root,cfg,'answer.py',candidate)


class JavaScriptChecks(unittest.TestCase):
    setUp=CoverageTests.setUp
    tearDown=CoverageTests.tearDown
    write=CoverageTests.write
    cfg=CoverageTests.cfg
    @unittest.skipUnless(shutil.which('node'),'Node not installed')
    def test_js_syntax_and_inherited_preloads_never_execute(self):
        sentinel=self.root/'executed'
        quoted=json.dumps(str(sentinel))
        self.write('code.mjs',"import {writeFileSync} from 'node:fs';\nwriteFileSync("+quoted+",'executed');\n")
        hook=self.write('hook.cjs',"require('node:fs').writeFileSync("+quoted+",'preloaded');")
        cfg=self.cfg(['code.mjs'])
        with patch.dict(os.environ,{'NODE_OPTIONS':'--require '+str(hook),'NODE_PATH':str(self.root)}):
            r=run(self.root,cfg)
        self.assertEqual(r['results'][0]['status'],'PASS');self.assertFalse(sentinel.exists())
        self.assertIn('node',r['environment'])
        self.assertEqual(r['coverage'][0]['checked_dimensions'],['syntax'])

    @unittest.skipUnless(shutil.which('node'),'Node not installed')
    def test_js_broken_syntax_blocks(self):
        self.write('answer.js','const x = ;\n');r=run(self.root,self.cfg(['answer.js']))
        self.assertEqual(r['status'],'BLOCKED')
        self.assertEqual(r['results'][0]['findings'][0]['code'],'javascript-syntax')

    @unittest.skipUnless(shutil.which('node'),'Node not installed')
    def test_mjs_and_cjs_grammar_are_respected(self):
        self.write('module.mjs','export const n = 1;\n');self.write('common.cjs','export const n = 1;\n')
        r=run(self.root,self.cfg(['module.mjs','common.cjs']))
        statuses={x['task']['artifact']:x['status'] for x in r['results']}
        self.assertEqual(statuses,{'common.cjs':'FAIL','module.mjs':'PASS'})

    def test_missing_node_is_not_a_pass(self):
        self.write('answer.js','const x = 1;\n');cfg=self.cfg(['answer.js'])
        with patch('adapters.shutil.which',return_value=None):r=run(self.root,cfg)
        self.assertEqual(r['status'],'BLOCKED');self.assertEqual(r['results'][0]['status'],'NOT_TESTED')
        self.assertEqual(r['coverage'][0]['coverage_status'],'CHECKS_UNAVAILABLE')


class CohortRoutingTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
    def tearDown(self):self.tmp.cleanup()
    def row(self,n,corpus='a'*64,protocol='b'*64,split='validation'):
        repo='example/tool'+str(n);commit='c'*40
        metrics={'recall':1.0,'clean_case_false_alarm_rate':0.0,'cases':40,'positive_cases':20,'negative_controls':20}
        report={'subject':{'repo':repo,'commit':commit},'metrics':metrics,'corpus_sha256':corpus,'baseline_comparison':'IMPROVED'}
        if protocol is not None:report.update(protocol_sha256=protocol,split=split)
        name='report'+str(n)+'.json';(self.root/name).write_text(json.dumps(report))
        evidence='review'+str(n)+'.txt';(self.root/evidence).write_text('Synthetic qualification fixture, not real upstream evaluation.')
        row={'repo':repo,'github_id':str(n),'visibility':'public','state':'approved','domains':['code'],
             'reviewer':'fixture','rationale':'Synthetic test only','commit':commit,
             'evidence':[{'path':'README.md','blob_sha':'d'*40,'url':'https://github.com/'+repo+'/blob/'+commit+'/README.md'}],
             'benchmark':{'status':'MEASURED','report_file':name,'report_sha256':sha(self.root/name),
                          'corpus_sha256':corpus,'metrics':metrics,'baseline_comparison':'IMPROVED'},
             'review_evidence':[{'path':evidence,'sha256':sha(self.root/evidence)}],
             'role':'test-role-'+str(n),'measured_cost':{'context_chars':100,'runtime_ms':10}}
        row.update({key:'PASS' for key in ('license_review','permissions_review','dependency_review','source_review','benchmark_review','corpus_review')})
        return row

    def test_different_corpora_are_not_ranked(self):
        rows=[self.row(1),self.row(2,corpus='f'*64)]
        result=route(rows,'code',self.root)
        self.assertEqual(result['status'],'NEEDS_COMPARABLE_EVIDENCE');self.assertEqual(result['selected'],[])
        self.assertEqual(len(result['cohorts']),2);self.assertEqual(len(result['unranked']),2)
        chosen=route(rows,'code',self.root,cohort=result['cohorts'][0]['id'])
        self.assertEqual(len(chosen['selected']),1);self.assertEqual(chosen['comparison'],'SINGLE_CANDIDATE_NOT_RANKED')

    def test_same_corpus_different_protocol_or_split_are_not_ranked(self):
        for kwargs in ({'protocol':'f'*64},{'split':'development'}):
            with self.subTest(kwargs=kwargs):
                result=route([self.row(1),self.row(2,**kwargs)],'code',self.root)
                self.assertEqual(result['status'],'NEEDS_COMPARABLE_EVIDENCE')

    def test_missing_identity_is_unknown_not_shared(self):
        result=route([self.row(1,protocol=None),self.row(2,protocol=None)],'code',self.root)
        self.assertEqual(result['status'],'NEEDS_COMPARABLE_EVIDENCE')
        self.assertTrue(all(not c['comparable_identity_available'] for c in result['cohorts']))

    def test_one_legacy_record_is_shortlisted_without_efficacy_ranking(self):
        result=route([self.row(1,protocol=None)],'code',self.root)
        self.assertEqual(len(result['selected']),1);self.assertEqual(result['comparison'],'SINGLE_CANDIDATE_NOT_RANKED')

    def test_same_explicit_identity_allows_budgeted_shortlist(self):
        result=route([self.row(1),self.row(2)],'code',self.root,max_context=150)
        self.assertEqual(len(result['selected']),1);self.assertEqual(result['comparison'],'SHARED_EVIDENCE_COHORT')
        self.assertTrue(any(x['reason']=='budget exceeded' for x in result['excluded']))

    def test_evidence_change_removes_candidate(self):
        row=self.row(1);(self.root/'review1.txt').write_text('Changed')
        self.assertEqual(route([row],'code',self.root)['selected'],[])


if __name__=='__main__':unittest.main()
