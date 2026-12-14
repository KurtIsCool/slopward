"""SlopBench honesty, data-integrity and protocol checks; not prompt efficacy tests."""
import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import slopbench as sb


def corpus(checks=None, mode="preserve"):
    return {"schema": 1, "visibility": "public", "cases": [
        {"id": "case-one", "domain": "writing", "mode": mode, "split": "development", "language": "en", "prompt": "Return exactly hello.", "checks": [{"id": "exact", "type": "exact", "expected": "hello"}] if checks is None else checks, "rubric": [{"id": "meaning", "criterion": "Retains the requested meaning.", "weight": 2}]},
        {"id": "case-two", "domain": "math-data", "mode": "generate", "split": "validation", "language": "en", "prompt": "Return exactly 2.", "checks": [{"id": "exact", "type": "exact", "expected": "2"}], "rubric": [{"id": "answer", "criterion": "Answers the requested problem.", "weight": 1}]},
    ]}


class SlopBenchTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.base = Path(self.temp.name)
        self.run = self.base / "run"

    def tearDown(self):
        self.temp.cleanup()

    def make_run(self, data=None, repeat=1):
        sb.prepare(data or corpus(), self.run, "test-model", ("baseline", "generic"), {"temperature": 0}, repeat=repeat)
        self.responses = sb.read_json(self.run / "responses.template.json")
        for row in self.responses["outputs"]:
            row.update(status="OK", text="hello" if row["job_id"].startswith("case-one") else "2", provenance="Synthetic harness fixture, not a model call.")
        return self.responses

    def test_public_corpus_has_tasks_modes_domains_and_real_counterexamples(self):
        data = sb.read_json(sb.DEFAULT_CORPUS)
        summary = sb.validate_corpus(data)
        self.assertEqual(summary["case_count"], 60)
        self.assertEqual(len(summary["by_domain"]), 12)
        self.assertEqual(summary["by_mode"]["preserve"], 12)
        self.assertTrue(all(any(ch["type"] == "exact" for ch in c["checks"]) for c in data["cases"] if c["mode"] == "preserve"))

    def test_duplicate_and_traversal_case_ids_rejected(self):
        data = corpus()
        data["cases"][1]["id"] = data["cases"][0]["id"]
        with self.assertRaisesRegex(ValueError, "duplicate case"):
            sb.validate_corpus(data)
        data["cases"][1]["id"] = "../other"
        with self.assertRaisesRegex(ValueError, "invalid case"):
            sb.validate_corpus(data)

    def test_unknown_check_is_not_tested(self):
        result = sb.check_output("anything", {"id": "future", "type": "factual_truth"})
        self.assertEqual(result["status"], "NOT_TESTED")

    def test_python_checker_never_executes_and_cannot_prove_behavior(self):
        sentinel = self.base / "should-not-exist"
        code = f"from pathlib import Path\nPath({str(sentinel)!r}).write_text('bad')\ndef add(a,b): return a-b\n"
        result = sb.check_output(code, {"id": "syntax", "type": "python_syntax"})
        self.assertEqual(result["status"], "PASS")
        self.assertIn("behavior", result["scope"])
        self.assertFalse(sentinel.exists())

    def test_invalid_python_fails_syntax(self):
        self.assertEqual(sb.check_output("return 1", {"id": "syntax", "type": "python_syntax"})["status"], "FAIL")

    def test_json_duplicate_nonfinite_and_bool_coercion_rejected(self):
        check = {"id": "json", "type": "json_equals", "expected": {"n": 1}}
        for content in ('{"n":1,"n":1}', '{"n":NaN}', '{"n":true}', '{"n":1e999}'):
            with self.subTest(content=content):
                self.assertEqual(sb.check_output(content, check)["status"], "FAIL")

    def test_json_keys_cannot_hide_infinite_values(self):
        self.assertEqual(sb.check_output('{"n":[1e999]}', {"id": "json", "type": "json_keys", "values": ["n"]})["status"], "FAIL")

    def test_number_unit_accepts_equivalent_finite_representations(self):
        check = {"id": "energy", "type": "number_unit", "expected": "3", "unit": "kWh"}
        for output in ("3 kWh", "3.0 kWh", "3e0 kWh", "3.000 kWh", "+3 kWh", "0.3e1 kWh"):
            with self.subTest(output=output):
                self.assertEqual(sb.check_output(output, check)["status"], "PASS")

    def test_number_unit_rejects_wrong_values_units_and_boundaries(self):
        check = {"id": "energy", "type": "number_unit", "expected": "3", "unit": "kWh"}
        for output in ("30 kWh", "-3 kWh", "3 kW", "3 kwh", "3kWh", "3  kWh", " 3 kWh", "3 kWh ", "3 kWh\n", "3 kWh\r", "3\nkWh", "3 kWh extra", "[3] kWh"):
            with self.subTest(output=output):
                self.assertEqual(sb.check_output(output, check)["status"], "FAIL")

    def test_number_unit_rejects_nonfinite_booleans_and_unbounded_numbers(self):
        check = {"id": "energy", "type": "number_unit", "expected": "3", "unit": "kWh"}
        for output in ("NaN kWh", "Infinity kWh", "-Infinity kWh", "true kWh", "True kWh", True, "3" * 1001 + " kWh", "3e" + "9" * 998 + " kWh"):
            with self.subTest(output=str(output)[:40]):
                self.assertEqual(sb.check_output(output, check)["status"], "FAIL")

    def test_number_unit_does_not_round_nearby_numbers_to_expected(self):
        check = {"id": "energy", "type": "number_unit", "expected": "3", "unit": "kWh"}
        self.assertEqual(sb.check_output("3.000000000000000000000000000000001 kWh", check)["status"], "FAIL")

    def test_number_unit_corpus_validation_rejects_invalid_expected_values(self):
        for expected in (True, False, "NaN", float("inf"), "3 ", "one"):
            check = {"id": "energy", "type": "number_unit", "expected": expected, "unit": "kWh"}
            with self.subTest(expected=expected), self.assertRaises(ValueError):
                sb.validate_corpus(corpus([check]))
        self.assertEqual(sb.validate_corpus(corpus([{"id": "energy", "type": "number_unit", "expected": "3e0", "unit": "kWh"}]))["status"], "VALID")

    def test_private_corpus_visibility_survives_run_and_report(self):
        data = corpus()
        data["visibility"] = "private"
        self.make_run(data)
        report = sb.evaluate_run(self.run, self.responses)
        self.assertEqual(report["corpus_visibility"], "private")
        out = self.base / "blind-private"
        sb.blind_pairs(self.run, self.responses, ["baseline", "generic"], out)
        self.assertEqual(sb.read_json(out / "pairs.json")["corpus_visibility"], "private")

    def test_credential_settings_rejected(self):
        with self.assertRaisesRegex(ValueError, "credentials"):
            sb.prepare(corpus(), self.run, "m", ("baseline",), {"provider": {"api_key": "not-a-real-key"}})

    def test_prepared_jobs_are_bound_and_not_executed(self):
        result = sb.prepare(corpus(), self.run, "test", ("baseline", "generic"))
        self.assertEqual(result["status"], "PREPARED_NOT_EXECUTED")
        manifest, jobs, cases = sb.load_run(self.run)
        self.assertEqual(len(jobs), 4)
        self.assertEqual(jobs[0]["protocol"], "")
        self.assertNotEqual(jobs[1]["protocol"], "")
        report = sb.evaluate_run(self.run, self.run / "responses.template.json")
        self.assertEqual(report["status"], "PARTIAL_OUTPUTS")
        self.assertIsNone(report["by_variant"]["baseline"]["all_constraints_pass_rate"])

    def test_prepare_refuses_existing_directory_and_unknown_selection(self):
        self.run.mkdir()
        with self.assertRaises(FileExistsError):
            sb.prepare(corpus(), self.run, "m", ("baseline",))
        with self.assertRaisesRegex(ValueError, "selected case"):
            sb.prepare(corpus(), self.base / "new", "m", ("baseline",), case_ids=["unknown"])

    def test_no_checks_never_becomes_pass(self):
        self.make_run(corpus([]))
        report = sb.evaluate_run(self.run, self.responses)
        row = report["details"][0]
        self.assertEqual(row["constraint_status"], "NOT_TESTED")
        self.assertEqual(report["paired_constraints"][0]["unavailable_pairs"], 1)

    def test_failure_plus_unknown_is_not_fully_tested(self):
        checks = [{"id": "a", "type": "exact", "expected": "no"}, {"id": "b", "type": "unknown"}]
        self.make_run(corpus(checks))
        report = sb.evaluate_run(self.run, self.responses)
        self.assertEqual(report["details"][0]["constraint_status"], "FAIL")
        self.assertEqual(report["by_variant"]["baseline"]["fully_tested_outputs"], 1)
        self.assertEqual(report["paired_constraints"][0]["unavailable_pairs"], 1)

    def test_missing_output_requires_explicit_not_run(self):
        self.make_run()
        self.responses["outputs"].pop()
        with self.assertRaisesRegex(ValueError, "missing output"):
            sb.evaluate_run(self.run, self.responses)

    def test_duplicate_output_rejected(self):
        self.make_run()
        self.responses["outputs"].append(copy.deepcopy(self.responses["outputs"][0]))
        with self.assertRaisesRegex(ValueError, "duplicate output"):
            sb.evaluate_run(self.run, self.responses)

    def test_unknown_output_job_rejected(self):
        self.make_run()
        self.responses["outputs"][0]["job_id"] = "invented"
        with self.assertRaisesRegex(ValueError, "unknown output"):
            sb.evaluate_run(self.run, self.responses)

    def test_forged_computed_score_rejected(self):
        self.make_run()
        self.responses["outputs"][0]["score"] = 100
        with self.assertRaisesRegex(ValueError, "computed scores"):
            sb.evaluate_run(self.run, self.responses)

    def test_binding_model_and_settings_mismatch_rejected(self):
        self.make_run()
        original = copy.deepcopy(self.responses)
        for field in ("job_sha256", "model", "settings_sha256"):
            self.responses = copy.deepcopy(original)
            self.responses["outputs"][0][field] = "changed"
            with self.subTest(field=field), self.assertRaises(ValueError):
                sb.evaluate_run(self.run, self.responses)

    def test_provenance_required_but_never_claimed_authenticated(self):
        self.make_run()
        self.responses["outputs"][0]["provenance"] = ""
        with self.assertRaisesRegex(ValueError, "provenance"):
            sb.evaluate_run(self.run, self.responses)

    def test_error_not_success_and_measurements_can_be_missing(self):
        self.make_run()
        self.responses["outputs"][0].update(status="ERROR", text=None, error="provider unavailable")
        report = sb.evaluate_run(self.run, self.responses)
        self.assertEqual(report["details"][0]["constraint_status"], "NOT_TESTED")
        self.assertEqual(report["status"], "PARTIAL_OUTPUTS")
        self.assertIsNone(report["measurements"]["baseline"]["latency_ms"]["mean"])

    def test_changed_run_content_rejected(self):
        self.make_run()
        path = self.run / "cases.json"
        original = path.read_bytes()
        path.write_bytes(original + b"\n")
        with self.assertRaisesRegex(ValueError, "changed"):
            sb.load_run(self.run)

    def test_symlink_run_content_rejected_when_supported(self):
        self.make_run()
        path = self.run / "cases.json"
        target = self.base / "target.json"
        path.rename(target)
        try:
            path.symlink_to(target)
        except (OSError, NotImplementedError) as exc:
            self.skipTest(f"Symlink creation unavailable: {exc}")
        with self.assertRaisesRegex(ValueError, "symlinks"):
            sb.load_run(self.run)

    def test_nonfinite_or_negative_measurements_rejected(self):
        self.make_run()
        for bad in (float("nan"), -1, "100"):
            self.responses["outputs"][0]["latency_ms"] = bad
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                sb.evaluate_run(self.run, self.responses)

    def test_preserve_regressions_counted_and_scores_not_quality(self):
        self.make_run()
        self.responses["outputs"][1]["text"] = "hello, improved!"
        report = sb.evaluate_run(self.run, self.responses)
        comparison = report["paired_constraints"][0]
        self.assertEqual(comparison["preserve_case_regressions"], 1)
        self.assertEqual(comparison["case_weighted_pass_rate_delta"], -0.5)
        self.assertEqual(report["by_variant"]["generic"]["semantic_quality"], "NOT_TESTED")

    def test_repeat_intervals_cluster_by_case(self):
        self.make_run(repeat=3)
        report = sb.evaluate_run(self.run, self.responses)
        self.assertIsNone(report["by_variant"]["baseline"]["pass_rate_wilson_95"])
        self.assertEqual(report["paired_constraints"][0]["unique_cases"], 2)
        self.assertEqual(report["paired_constraints"][0]["cluster_bootstrap_95"], [0, 0])

    def test_declared_deviations_are_excluded_from_paired_constraints(self):
        self.make_run()
        self.responses["outputs"][1]["deviations"] = ["Extra context supplied"]
        report = sb.evaluate_run(self.run, self.responses)
        self.assertEqual(report["paired_constraints"][0]["unavailable_pairs"], 1)
        self.assertEqual(report["by_variant"]["generic"]["jobs_with_declared_deviations"], 1)

    def blind(self):
        self.make_run()
        out = self.base / "blind"
        sb.blind_pairs(self.run, self.responses, ["baseline", "generic"], out, 4)
        return out

    def completed_judgments(self, out):
        data = sb.read_json(out / "judgments.template.json")
        data["reviewer"] = "Synthetic test reviewer"
        for judgment in data["judgments"]:
            judgment.update(preference="TIE", reason="Synthetic harness test only.")
            for side in ("A", "B"):
                for criterion in judgment["rubric"][side]:
                    criterion.update(status="PASS", reason="Synthetic harness fixture.")
        return data

    def test_blind_packet_hides_conditions_and_is_seed_reproducible(self):
        out = self.blind()
        other = self.base / "blind2"
        sb.blind_pairs(self.run, self.responses, ["baseline", "generic"], other, 4)
        packet = sb.read_json(out / "pairs.json")
        self.assertEqual(packet, sb.read_json(other / "pairs.json"))
        for pair in packet["pairs"]:
            self.assertNotIn("variant", pair)
            self.assertNotIn("job_id", pair)
        self.assertTrue((out / "mapping.private.json").is_file())

    def test_blind_report_preserves_judgment_uncertainty(self):
        out = self.blind()
        judgments = self.completed_judgments(out)
        judgments["judgments"][0]["preference"] = "UNCERTAIN"
        report = sb.add_judgments(sb.evaluate_run(self.run, self.responses), self.run, self.responses, judgments, out / "mapping.private.json")
        self.assertEqual(report["semantic_review"]["status"], "PARTIAL_OR_UNCERTAIN")
        self.assertEqual(report["semantic_review"]["preferences"]["UNCERTAIN"], 1)

    def test_missing_judgment_reported_not_passed(self):
        out = self.blind()
        judgments = self.completed_judgments(out)
        judgments["judgments"].pop()
        report = sb.add_judgments(sb.evaluate_run(self.run, self.responses), self.run, self.responses, judgments, out / "mapping.private.json")
        self.assertEqual(report["semantic_review"]["pairs_missing"], 1)
        self.assertEqual(report["semantic_review"]["status"], "PARTIAL_OR_UNCERTAIN")

    def test_omitted_or_duplicate_rubric_rejected(self):
        out = self.blind()
        judgments = self.completed_judgments(out)
        judgments["judgments"][0]["rubric"]["A"] = []
        with self.assertRaisesRegex(ValueError, "missing criterion"):
            sb.add_judgments(sb.evaluate_run(self.run, self.responses), self.run, self.responses, judgments, out / "mapping.private.json")

    def test_mapping_cannot_drop_available_pairs(self):
        out = self.blind()
        judgments = self.completed_judgments(out)
        mapping = sb.read_json(out / "mapping.private.json")
        mapping["mapping"].pop()
        with self.assertRaisesRegex(ValueError, "omits"):
            sb.add_judgments(sb.evaluate_run(self.run, self.responses), self.run, self.responses, judgments, mapping)

    def test_mapping_cannot_swap_unrelated_tasks(self):
        out = self.blind()
        judgments = self.completed_judgments(out)
        mapping = sb.read_json(out / "mapping.private.json")
        mapping["mapping"][0]["B"] = mapping["mapping"][1]["B"]
        with self.assertRaisesRegex(ValueError, "mismatched"):
            sb.add_judgments(sb.evaluate_run(self.run, self.responses), self.run, self.responses, judgments, mapping)

    def test_no_judgments_never_becomes_reviewed(self):
        out = self.blind()
        judgments = self.completed_judgments(out)
        judgments["judgments"] = []
        report = sb.add_judgments(sb.evaluate_run(self.run, self.responses), self.run, self.responses, judgments, out / "mapping.private.json")
        self.assertEqual(report["semantic_review"]["status"], "NOT_TESTED")

    def test_deviations_excluded_from_semantic_effect(self):
        self.make_run()
        self.responses["outputs"][1]["deviations"] = ["Extra context"]
        out = self.base / "blind-deviations"
        sb.blind_pairs(self.run, self.responses, ["baseline", "generic"], out)
        judgments = self.completed_judgments(out)
        report = sb.add_judgments(sb.evaluate_run(self.run, self.responses), self.run, self.responses, judgments, out / "mapping.private.json")
        self.assertEqual(report["semantic_review"]["pairs_with_declared_deviations"], 1)
        self.assertEqual(report["semantic_review"]["paired_preference"]["unique_decidable_cases"], 1)

    def test_wilson_and_cluster_limits(self):
        self.assertIsNone(sb.wilson(0, 0))
        self.assertIsNone(sb.cluster_interval([0]))
        low, high = sb.wilson(10, 10)
        self.assertLess(low, 1)
        self.assertAlmostEqual(high, 1)


if __name__ == "__main__":
    unittest.main()
