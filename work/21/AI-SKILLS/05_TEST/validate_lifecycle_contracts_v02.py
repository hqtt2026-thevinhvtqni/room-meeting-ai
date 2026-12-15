"""Work 21 lifecycle contract v0.2 validator and semantic guardrails."""
from __future__ import annotations
import json
import unittest
from pathlib import Path
from typing import Any

try:
    from jsonschema import Draft202012Validator, FormatChecker
except ImportError as exc:
    raise SystemExit("DEPENDENCY_MISSING: install requirements-validation.txt") from exc

SCHEMA_PATH = Path(__file__).parents[1] / "03_ARCHITECTURE" / "SKILL_LIFECYCLE_DATA_CONTRACTS_V0.2.schema.json"
SCHEMA = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
Draft202012Validator.check_schema(SCHEMA)
VALIDATOR = Draft202012Validator(SCHEMA, format_checker=FormatChecker())
A = "sha256:" + "a" * 64
B = "sha256:" + "b" * 64
NOW = "2026-12-15T00:00:00Z"

def common(kind: str, suffix: str) -> dict[str, Any]:
    return {"record_type":kind,"schema_version":"0.2.0","work_id":"21",
            "record_id":"rec-"+suffix,"created_at":NOW,"source_refs":["evidence://"+suffix]}

def valid_records() -> dict[str, dict[str, Any]]:
    r=common("rollout","rollout"); r.update({"task_id":"task-1","skill_id":"research-skill","skill_version":"1.2.0","source_digest":A,"outcome":"SUCCESS","failure_codes":[],"evidence_refs":["evidence://run"],"redaction":{"secrets_removed":True,"sensitive_data_removed":True}})
    f=common("reflection_proposal","reflection"); f.update({"task_id":"task-1","skill_id":"research-skill","base_version":"1.2.0","hypothesis":"Improve traceability","proposed_change":"Add citation checks","supporting_rollout_refs":["rec-rollout"],"risk_level":"LOW","proposal_status":"PROPOSED"})
    c=common("candidate_version","candidate"); c.update({"skill_id":"research-skill","candidate_version":"1.3.0-rc.1","parent_version":"1.2.0","artifact_digest":B,"source_ref":"git:abc123","change_refs":["commit:abc123"],"contract_schema_version":"1.0.0","manifest_schema_version":"1.0.0","compatibility":"COMPATIBLE","supported_targets":["python-3.12"],"candidate_status":"READY_FOR_EVALUATION"})
    e=common("evaluation_report","evaluation"); e.update({"candidate_ref":"rec-candidate","candidate_digest":B,"baseline_version":"1.2.0","baseline_digest":A,"benchmark_id":"frozen-suite","benchmark_revision":"r3","benchmark_digest":A,"benchmark_partitions":["VALIDATION","REGRESSION","SECURITY"],"evaluator_id":"qe-agent","evaluator_version":"2.0.0","proposer_id":"builder-agent","independence":{"independent_of_proposer":True,"basis":"separate role","limitations":[]},"environment":{"runtime":"python-3.12","provider":"local","toolchain_ref":"lock:abc"},"checks":[{"check_id":"schema","result":"PASS","evidence_refs":["evidence://schema"]}],"case_results":[{"case_id":"val-1","partition":"VALIDATION","result":"PASS"},{"case_id":"reg-1","partition":"REGRESSION","result":"PASS"},{"case_id":"sec-1","partition":"SECURITY","result":"PASS"}],"baseline_case_results":[{"case_id":"val-1","partition":"VALIDATION","result":"PASS"},{"case_id":"reg-1","partition":"REGRESSION","result":"PASS"},{"case_id":"sec-1","partition":"SECURITY","result":"PASS"}],"gate_policy_version":"gate-1.0","overall_result":"PASS"})
    g=common("gate_decision","gate"); g.update({"candidate_ref":"rec-candidate","decision":"ACCEPT_FOR_STAGING","decision_owner":"independent-qe","evaluation_ref":"rec-evaluation","reason":"All checks passed","approval_policy_ref":"policy://staging"})
    n=common("continuity","continuity"); n.update({"task_id":"task-1","plan_id":"plan-1","record_kind":"PROGRESS","checkpoint_state":"IN_PROGRESS","next_actions":["run-validator"],"open_questions":[],"integrity_digest":A})
    p=common("promotion_event","promotion"); p.update({"event_id":"event-promote-1","skill_id":"research-skill","candidate_version":"1.3.0-rc.1","candidate_digest":B,"baseline_pointer":"registry://research-skill/1.2.0","new_pointer":"registry://research-skill/1.3.0-rc.1","target_environment":"staging","actor_id":"release-operator","approval_policy_ref":"policy://staging","gate_decision_ref":"rec-gate","evaluation_ref":"rec-evaluation","timestamp":NOW,"readback":{"verified":True,"observed_pointer":"registry://research-skill/1.3.0-rc.1","evidence_refs":["evidence://readback"]},"health_evidence_refs":["evidence://health"]})
    b=common("rollback_event","rollback"); b.update({"event_id":"event-rollback-1","skill_id":"research-skill","from_version":"1.3.0-rc.1","from_digest":B,"target_version":"1.2.0","target_digest":A,"reason":"Post-stage regression","trigger_evidence_refs":["evidence://regression"],"actor_id":"release-operator","approval_policy_ref":"policy://rollback","target_environment":"staging","pointer_before":"registry://research-skill/1.3.0-rc.1","pointer_after":"registry://research-skill/1.2.0","timestamp":NOW,"readback":{"verified":True,"observed_pointer":"registry://research-skill/1.2.0","evidence_refs":["evidence://rollback-readback"]}})
    return {"rollout":r,"reflection_proposal":f,"candidate_version":c,"evaluation_report":e,"gate_decision":g,"continuity":n,"promotion_event":p,"rollback_event":b}

def semantic_errors(record: dict[str, Any]) -> list[str]:
    errors=[]
    if record.get("record_type")=="evaluation_report":
        ind=record.get("independence",{})
        if ind.get("independent_of_proposer") and record.get("evaluator_id")==record.get("proposer_id"): errors.append("evaluator_must_differ_from_proposer")
        cases=record.get("case_results",[]); base=record.get("baseline_case_results",[])
        ids=[x.get("case_id") for x in cases]; base_ids=[x.get("case_id") for x in base]
        if len(ids)!=len(set(ids)): errors.append("duplicate_candidate_case_id")
        if set(ids)!=set(base_ids): errors.append("candidate_baseline_case_ids_must_match")
        if any(x.get("partition")=="OPTIMIZATION" for x in cases+base): errors.append("optimization_cases_must_not_be_held_out_results")
        if record.get("overall_result")=="PASS" and any(x.get("result")!="PASS" for x in record.get("checks",[])+cases): errors.append("overall_pass_requires_all_checks_and_cases_pass")
    if record.get("record_type")=="promotion_event" and record.get("readback",{}).get("observed_pointer")!=record.get("new_pointer"): errors.append("promotion_readback_pointer_mismatch")
    if record.get("record_type")=="rollback_event":
        rb=record.get("readback",{})
        if rb.get("observed_pointer")!=record.get("pointer_after"): errors.append("rollback_readback_pointer_mismatch")
        if record.get("pointer_before")==record.get("pointer_after"): errors.append("rollback_must_change_registry_pointer")
    return errors

class ContractTests(unittest.TestCase):
    def setUp(self): self.records=valid_records()
    def test_schema_definition(self): Draft202012Validator.check_schema(SCHEMA)
    def test_all_eight_contract_types(self):
        self.assertEqual(len(self.records),8)
        for name,rec in self.records.items():
            with self.subTest(record_type=name): self.assertEqual(list(VALIDATOR.iter_errors(rec)),[])
    def test_reject_v01_schema_version(self):
        x=dict(self.records["rollout"]); x["schema_version"]="0.1.0"; self.assertTrue(list(VALIDATOR.iter_errors(x)))
    def test_reject_unknown_type(self):
        x=dict(self.records["rollout"]); x["record_type"]="unknown"; self.assertTrue(list(VALIDATOR.iter_errors(x)))
    def test_reject_bad_digest(self):
        x=dict(self.records["candidate_version"]); x["artifact_digest"]="sha256:xyz"; self.assertTrue(list(VALIDATOR.iter_errors(x)))
    def test_reject_bad_semver(self):
        x=dict(self.records["candidate_version"]); x["candidate_version"]="v1"; self.assertTrue(list(VALIDATOR.iter_errors(x)))
    def test_reject_missing_benchmark_digest(self):
        x=dict(self.records["evaluation_report"]); del x["benchmark_digest"]; self.assertTrue(list(VALIDATOR.iter_errors(x)))
    def test_reject_unknown_property(self):
        x=dict(self.records["continuity"]); x["authority_token"]="forbidden"; self.assertTrue(list(VALIDATOR.iter_errors(x)))
    def test_reject_unverified_promotion(self):
        import copy
        x=copy.deepcopy(self.records["promotion_event"]); x["readback"]["verified"]=False; self.assertTrue(list(VALIDATOR.iter_errors(x)))
    def test_semantic_evaluator_proposer_conflict(self):
        x=dict(self.records["evaluation_report"]); x["proposer_id"]=x["evaluator_id"]; self.assertIn("evaluator_must_differ_from_proposer",semantic_errors(x))
    def test_semantic_optimization_leakage(self):
        import copy
        x=copy.deepcopy(self.records["evaluation_report"]); x["case_results"][0]["partition"]="OPTIMIZATION"; self.assertIn("optimization_cases_must_not_be_held_out_results",semantic_errors(x))
    def test_semantic_case_alignment(self):
        import copy
        x=copy.deepcopy(self.records["evaluation_report"]); x["baseline_case_results"].pop(); self.assertIn("candidate_baseline_case_ids_must_match",semantic_errors(x))
    def test_semantic_false_pass(self):
        import copy
        x=copy.deepcopy(self.records["evaluation_report"]); x["case_results"][0]["result"]="FAIL"; self.assertIn("overall_pass_requires_all_checks_and_cases_pass",semantic_errors(x))
    def test_semantic_promotion_pointer(self):
        import copy
        x=copy.deepcopy(self.records["promotion_event"]); x["readback"]["observed_pointer"]="registry://wrong"; self.assertIn("promotion_readback_pointer_mismatch",semantic_errors(x))
    def test_semantic_rollback_pointer(self):
        import copy
        x=copy.deepcopy(self.records["rollback_event"]); x["readback"]["observed_pointer"]="registry://wrong"; self.assertIn("rollback_readback_pointer_mismatch",semantic_errors(x))

if __name__=="__main__":
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(ContractTests))
    raise SystemExit(0 if result.wasSuccessful() else 1)
