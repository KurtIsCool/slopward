import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from evaluate import evaluate
class EvalTests(unittest.TestCase):
    def test_metrics_and_negative_control(self):
        cases=[{'id':'a','defects':['x','y']},{'id':'b','defects':[]}];pred=[{'id':'a','defects':['x']},{'id':'b','defects':['z']}]
        r=evaluate(cases,pred);self.assertEqual((r['true_positives'],r['false_positives'],r['false_negatives']),(1,1,1));self.assertEqual(r['f1'],.5);self.assertEqual(r['clean_case_false_alarm_rate'],1)
    def test_missing_case_rejected(self):
        with self.assertRaises(ValueError):evaluate([{'id':'a','defects':['x']}],[])
    def test_duplicate_case_rejected(self):
        a={'id':'a','defects':[]}
        with self.assertRaises(ValueError):evaluate([a,a],[a])
    def test_no_controls_or_hits_undefined(self):
        r=evaluate([{'id':'a','defects':['x']}],[{'id':'a','defects':[]}]);self.assertIsNone(r['precision']);self.assertIsNone(r['clean_case_false_alarm_rate']);self.assertEqual(r['recall'],0)
    def test_clean_only(self):
        r=evaluate([{'id':'a','defects':[]}],[{'id':'a','defects':[]}]);self.assertIsNone(r['recall']);self.assertEqual(r['clean_case_false_alarm_rate'],0)
if __name__=='__main__':unittest.main()
