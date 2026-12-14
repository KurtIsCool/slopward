"""Do not promote discovered names or stale attestations into evaluated rules."""
import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
from knowledge import audit, select, validate_card, principle_hash, file_hash


class KnowledgeTests(unittest.TestCase):
    def test_shipped_rules_are_not_approved(self):
        r = audit()
        self.assertEqual(r['status'], 'STRUCTURE_VALID')
        self.assertEqual(r['counts']['approved'], 0)
        self.assertTrue(r['principles'])
        self.assertFalse(select()['selected'])

    def test_explicit_experimental_selection_is_labeled_and_bounded(self):
        r = select(domain='writing', budget=600, include_proposed=True)
        self.assertEqual(r['status'], 'EXPERIMENTAL_SELECTION')
        self.assertLessEqual(r['characters'], 600)
        self.assertTrue(r['selected'])
        self.assertTrue(all(c['state'] != 'approved' for c in r['selected']))

    def test_state_label_without_evidence_cannot_approve(self):
        card = copy.deepcopy(audit()['principles'][0])
        card['state'] = 'approved'
        with self.assertRaisesRegex(ValueError, 'evaluation record required'):
            validate_card(card, ROOT)

    def test_conflicts_are_omitted_not_chosen_arbitrarily(self):
        a = copy.deepcopy(audit()['principles'][0])
        a['domains'] = ['universal']
        b = copy.deepcopy(a)
        b['id'] = a['id'] + '-opposite'
        b['value'] = 'opposite'
        b['instruction'] = 'The contradictory instruction is only test data.'
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/'rules.json'
            p.write_text(json.dumps({'schema':1, 'principles':[a,b]}))
            self.assertEqual(audit(p)['status'], 'REVIEW_REQUIRED')
            r = select(p, include_proposed=True)
            self.assertFalse(r['selected'])
            self.assertEqual({x['reason'] for x in r['omitted']}, {'unresolved declared conflict'})

    def test_duplicate_ids_fail(self):
        a = audit()['principles'][0]
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/'rules.json'
            p.write_text(json.dumps({'schema':1, 'principles':[a,a]}))
            with self.assertRaisesRegex(ValueError, 'duplicate principle id'):
                audit(p)

    def test_edited_approved_rule_cannot_reuse_old_evidence(self):
        card=copy.deepcopy(audit()['principles'][0]);card['state']='approved'
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);review=root/'review.txt';review.write_text('Synthetic review fixture only.')
            report=root/'report.json'
            binding=principle_hash(card)
            report.write_text(json.dumps({'status':'MEASURED','decision':'PROMOTE','corpus_sha256':'a'*64,'protocol_sha256':'b'*64,'principle_sha256':binding,'split':'validation'}))
            record={'status':'PASS','path':'review.txt','sha256':file_hash(review)}
            card['evaluation']={'reviewer':'fixture','decision_reason':'Synthetic test only','corpus_sha256':'a'*64,'protocol_sha256':'b'*64,'principle_sha256':binding,'split':'validation','report':{'path':'report.json','sha256':file_hash(report)},'independent_review':record,'license_review':record,'preservation_review':record}
            self.assertEqual(validate_card(card,root)['state'],'approved')
            for key,value in [('instruction','Never evaluated text.'),('domains',['code']),('exceptions',[]),('trigger','Changed condition.')]:
                changed=copy.deepcopy(card);changed[key]=value
                with self.subTest(key=key),self.assertRaisesRegex(ValueError,'principle changed'):
                    validate_card(changed,root)

    def test_retired_conflict_cannot_suppress_active_rule(self):
        a=copy.deepcopy(audit()['principles'][0]);a['domains']=['universal']
        b=copy.deepcopy(a);b.update(id=a['id']+'-retired',state='retired',value='opposite',instruction='Historical opposite rule.')
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'rules.json';p.write_text(json.dumps({'schema':1,'principles':[a,b]}))
            r=select(p,include_proposed=True)
            self.assertEqual([c['id'] for c in r['selected']],[a['id']])


if __name__ == '__main__':
    unittest.main()
