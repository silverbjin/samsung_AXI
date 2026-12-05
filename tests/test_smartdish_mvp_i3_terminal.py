import copy
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import smartdish_mvp_i3_terminal as terminal


SOURCE = "1" * 40
PROOF = "2" * 40
RUN = "20261204T153204Z-306025"
JOB = "job_31a7fb6d7cef"
CLAIM = "MVP_I3_STATIONARY_231b53c_306025"


def station():
    return dict(job_id=JOB, run_id=RUN, claim_id=CLAIM, source_sha=SOURCE,
                tested_source_sha="3" * 40, reviewer_source="4" * 40,
                scope="MVP_I3_STATIONARY_INDEPENDENT_REVIEW_ONLY",
                decision="STATIONARY_LIVE_PASS", motion_authorization="NONE",
                nav_goals=0, direct_velocity=0, residual=0, product_acceptance=False,
                goal_pass=False, original_exit_code=1,
                original_first_error="RuntimeError('P3_SHUTDOWN_RED')",
                archive_sha256="a" * 64, terminal_sha256="b" * 64,
                independent_review_sha256="c" * 64,
                teardown=dict(policy=terminal.POLICY, pass_gate=True,
                              cleanup_proven=True, blocking=[],
                              waived=["CRASH_OR_KILL:[gazebo-3] Segmentation fault"]))


def component(result="success", reported_next=None):
    run = 47446884176
    expected = dict(stage="G01", source_sha=SOURCE, run_id=str(run),
                    dispatch_authorized=False, product_acceptance=False)
    raw = json.dumps(expected | dict(run_attempt="1", result=result,
                     scope="MVP_G01_COMPONENT_NOT_PRODUCT_ACCEPTANCE")).encode()
    route = json.dumps(expected | dict(attempt="1", receipt_sha256=terminal.sha(raw),
                       next_work=reported_next or ("READY_MVP_G01_NATIVE_RUNTIME_CI"
                                                  if result == "success" else "ANALYZE_FIRST_RED"),
                       scope="SAME_WORKFLOW_COMPONENT_TERMINAL_NOT_EXTERNAL_RESTART")).encode()
    rows = dict(component=dict(id=10, status="completed", conclusion=result),
                terminal=dict(id=11, status="completed", conclusion="success"))
    files = dict.fromkeys(("i3_live_route.log", "i3_live_no_goal.log",
                           "i3_stationary_review.log", "mvp_gazebo_teardown.log"), b"\nOK\n")
    files["result.json"] = raw
    return terminal.prove_component(run, SOURCE, rows, (12, "a" * 64, files),
                                    (13, "b" * 64, {"route.json": route}))


def product(status, claim=None):
    return dict(branch=terminal.PRODUCT, owner_acceptance="HOLD", product_acceptance=False,
                policy={"gazebo_teardown": "OWNER_20261205_DIAGNOSTIC_ONLY_KEEP_OTHER_GATES"},
                integrated_profile={"i3_preparation": {"stationary_wiring": {},
                                                       "integrated_route_wiring": {}}},
                next=dict(status=status, claim=claim, job=None))


def controller(status, active=None):
    return dict(branch=terminal.CONTROLLER, activation=False,
                mvp_runtime_lightweight=dict(next=status, active_local_diagnostic=active))


class TerminalTests(unittest.TestCase):
    def stationary(self):
        return terminal.prove_stationary(PROOF, json.dumps(station()).encode(), JOB)

    def test_component_transitions_from_exact_source_and_preserves_authority(self):
        item = component()
        state, result = terminal.product_transition(product(terminal.CI_WAIT), SOURCE, item)
        self.assertEqual(result, "COMPONENT_JOINED")
        self.assertEqual(state["next"], dict(status=terminal.CI_READY, claim=None, job=None))
        self.assertFalse(terminal.stage(state)["integrated_route_wiring"]["component_join"]
                         ["dispatch_authorized"])
        self.assertEqual(state["owner_acceptance"], "HOLD")
        self.assertIs(terminal.product_transition(state, PROOF, item)[0], state)

    def test_wrong_component_scope_or_drift_cannot_advance(self):
        with self.assertRaisesRegex(ValueError, "TERMINAL_RECEIPT"):
            component(reported_next=terminal.CI_READY)
        with self.assertRaisesRegex(ValueError, "STALE_I3_CI"):
            terminal.product_transition(product(terminal.CI_WAIT), PROOF, component())

    def test_prior_journal_append_keeps_exact_ci_qualification(self):
        old = product(terminal.CI_WAIT)
        current = copy.deepcopy(old)
        current["i3_terminal_journal"] = {"stationary": "verified"}
        advanced, _ = terminal.product_transition(current, PROOF, component(),
                                                 component_source=old)
        self.assertEqual(advanced["next"]["status"], terminal.CI_READY)
        current["policy"]["gazebo_teardown"] = "changed"
        with self.assertRaisesRegex(ValueError, "STALE_I3_CI"):
            terminal.product_transition(current, PROOF, component(), component_source=old)

    def test_failed_component_has_no_claim_and_holds(self):
        state, _ = terminal.product_transition(product(terminal.CI_WAIT), SOURCE,
                                               component(result="failure"))
        self.assertEqual(state["next"], dict(status=terminal.CI_HOLD, claim=None, job=None))

    def test_stationary_publishes_product_once_and_resumes_interrupted_mirror(self):
        item, review = self.stationary()
        claim = dict(scope=terminal.STATIONARY_SCOPE, id=CLAIM, run_id=RUN,
                     tested_source_sha=review["tested_source_sha"])
        active = dict(scope=terminal.STATIONARY_SCOPE, claim_id=CLAIM, run_id=RUN,
                      job_id=JOB, source_sha=SOURCE)
        product_store = [SOURCE, product(terminal.STATIONARY_WAIT, claim)]
        controller_store = [PROOF, controller("WAIT_MVP_I3_STATIONARY_LIVE_RETRY_TERMINAL_JOIN",
                                              active)]
        writes = []

        def publish_product(parent, ledger, _):
            self.assertEqual(parent, product_store[0])
            product_store[:] = ["5" * 40, ledger]
            writes.append("product")
            return product_store[0]

        def interrupted(*_):
            raise OSError("stopped after product commit")

        def publish_controller(parent, plan, _):
            self.assertEqual(parent, controller_store[0])
            controller_store[:] = ["6" * 40, plan]
            writes.append("controller")
            return controller_store[0]

        with self.assertRaises(OSError):
            terminal.recover(tuple(controller_store), tuple(product_store), item, review,
                             publish_product=publish_product, publish_controller=interrupted)
        self.assertEqual(product_store[1]["next"]["status"], terminal.TEARDOWN_WAIT)
        self.assertIsNotNone(controller_store[1]["mvp_runtime_lightweight"]["active_local_diagnostic"])
        for _ in range(2):
            outcome = terminal.recover(tuple(controller_store), tuple(product_store), item, review,
                                       publish_product=publish_product,
                                       publish_controller=publish_controller)
            self.assertEqual(outcome["state"], "DUPLICATE_NOOP")
        self.assertIsNone(controller_store[1]["mvp_runtime_lightweight"]["active_local_diagnostic"])
        self.assertEqual(writes, ["product", "controller"])

    def test_late_already_closed_stationary_preserves_new_product_next(self):
        item, review = self.stationary()
        ledger = product(terminal.CI_READY)
        terminal.stage(ledger)["stationary_wiring"]["actual"] = review
        updated, decision = terminal.product_transition(ledger, PROOF, item, review)
        self.assertEqual(decision, "STATIONARY_ALREADY_CLOSED")
        self.assertEqual(updated["next"], ledger["next"])
        conflicting = copy.deepcopy(item)
        conflicting["proof"]["terminal_sha256"] = "d" * 64
        with self.assertRaisesRegex(ValueError, "I3_EVENT_CONFLICT"):
            terminal.product_transition(updated, PROOF, conflicting, review)

    def test_startup_failure_cannot_use_teardown_exception(self):
        review = station()
        review["original_first_error"] = "LAUNCH_EARLY_EXIT"
        with self.assertRaisesRegex(ValueError, "STATIONARY_FIRST_FAULT"):
            terminal.prove_stationary(PROOF, json.dumps(review).encode(), JOB)

    def test_live_route_closes_exact_claim_to_diagnostic_next(self):
        for result, expected in (("PASS", terminal.ROUTE_PASS_NEXT),
                                 ("HOLD", terminal.ROUTE_RED_NEXT)):
            with self.subTest(result=result):
                release = dict(scope=terminal.ROUTE_SCOPE, run_id=RUN, i3_route={"claim_id": CLAIM})
                receipt = dict(scope=terminal.ROUTE_SCOPE, run_id=RUN, claim_id=CLAIM,
                               source_sha=SOURCE, job_id=JOB, owner_acceptance="HOLD",
                               product_acceptance=False, strict_b="NOT_RUN", cleanup_verified=True,
                               archive_index_verified=True, archive_sha256="a" * 64,
                               terminal_sha256="b" * 64, independent_review_sha256="c" * 64,
                               result=result, exit_code=0 if result == "PASS" else 1,
                               first_fault=None if result == "PASS" else "RAW_STOP_HOLD",
                               native_rtf=dict.fromkeys(("TO_TABLE", "TO_RETURN", "TO_HOME",
                                                         "ALL_ACTIVE"), .44) if result == "PASS" else None)
                data = json.dumps(receipt).encode()
                item = terminal.prove_route(PROOF, data, JOB, SOURCE, release)
                state = product(terminal.ROUTE_CLAIMED,
                                dict(scope=terminal.ROUTE_SCOPE, id=CLAIM, run_id=RUN))
                active = dict(scope=terminal.ROUTE_SCOPE, run_id=RUN, claim_id=CLAIM,
                              source_sha=SOURCE, job_id=JOB)
                updated, _ = terminal.product_transition(state, PROOF, item)
                mirror = terminal.controller_transition(controller("WAIT_ROUTE", active), item, PROOF)
                self.assertEqual(updated["next"], dict(status=expected, claim=None, job=None))
                self.assertEqual(mirror["mvp_runtime_lightweight"]["next"], expected)
                self.assertFalse(updated["product_acceptance"])
                self.assertIsNone(mirror["mvp_runtime_lightweight"]["active_local_diagnostic"])
                self.assertEqual(terminal.product_transition(updated, PROOF, item)[1], "DUPLICATE_NOOP")
                with self.assertRaisesRegex(ValueError, "ROUTE_TERMINAL_IDENTITY"):
                    terminal.prove_route(PROOF, data, "job_abcd", SOURCE, release)


if __name__ == "__main__":
    unittest.main()
