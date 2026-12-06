"""Reconcile I3 terminal evidence on the existing Level 5 receiver."""
import argparse
import copy
import json
import math
import re

from smartdish_mvp_ci_relay import (
    CONTROLLER, HASH, HEX, PLAN, PRODUCT, RECEIVER, api, artifact, decode, head,
    identity, jobs, need, number, read, sha,
)
from smartdish_mvp_level5 import BASE, atomic_report, context, save
from smartdish_qw_copilot_reconcile import remote_bytes
from smartdish_qw_terminal import canonical

PRODUCT_LEDGER = "docs/reports/smartdish/e/performance/MVP_RUNTIME_LIGHTWEIGHT_STATE.json"
I3_REGISTRY = ".github/smartdish/qw_copilot/mvp_i3_terminal_registry.json"
EVIDENCE = "docs/reports/smartdish/e/performance/evidence/mvp_i3_preparation/"
STATIONARY_RECEIPT = EVIDENCE + "stationary_live_owner_teardown_join.json"
COMPONENT_BUILD = EVIDENCE + "integrated_route_component_build.json"
COMPONENT_REPORT = "docs/reports/smartdish/e/performance/MVP_I3_C_I4_INTEGRATED_ROUTE_WIRING_EDU_KO.md"
STATIONARY_WAIT = "MVP_I3_LIVE_NO_GOAL_CLAIMED"
TEARDOWN_WAIT = "WAIT_MVP_I3_TEARDOWN_POLICY_COMPONENT_CI"
CI_WAIT = "WAIT_MVP_I3_C_I4_INTEGRATED_ROUTE_COMPONENT_CI"
CI_READY = "READY_MVP_I3_C_I4_INTEGRATED_ROUTE_ADMISSION"
CI_HOLD = "HOLD_MVP_I3_C_I4_COMPONENT_CI_RED"
ROUTE_CLAIMED = "MVP_I3_C_I4_ROUTE_CLAIMED"
ROUTE_PASS_NEXT = "READY_MVP_I5_INTEGRATED_RTF_BOTTLENECK_REVIEW"
ROUTE_RED_NEXT = "READY_MVP_I3_C_I4_FIRST_FAULT_DIAGNOSIS"
ROUTE_RELEASE = "docs/reports/smartdish/e/performance/MVP_G06_OWNER_DIAGNOSTIC_RELEASE.json"
COMPONENT_WORKFLOW = ".github/workflows/smartdish-mvp-g01.yml"
STATIONARY_SCOPE = "MVP_I3_OWNER_GUI_OFF_NATIVE_STATIONARY_ONLY"
ROUTE_SCOPE = "MVP_I3_C_I4_INTEGRATED_GUI_OFF_ROUTE_DIAGNOSTIC_ONLY"
POLICY = "OWNER_20261205_GAZEBO_TEARDOWN_DIAGNOSTIC_ONLY"


def stage(product):
    return product["integrated_profile"]["i3_preparation"]


def read_json(path, pin):
    return decode(remote_bytes(path, pin))


def event(kind, identity_fields, proof, next_status):
    key = sha(canonical({"kind": kind, **identity_fields}))
    return {"event_id": key, "kind": kind, **identity_fields,
            "proof": proof, "next": next_status}


def prove_stationary(review_commit, raw, job_id):
    review = decode(raw)
    need(HEX.fullmatch(review_commit) and re.fullmatch(r"job_[a-f0-9]+", job_id)
         and review["job_id"] == job_id
         and re.fullmatch(r"\d{8}T\d{6}Z-\d+", review["run_id"])
         and re.fullmatch(r"MVP_I3_STATIONARY_[a-f0-9]+_\d+", review["claim_id"])
         and review["scope"] == "MVP_I3_STATIONARY_INDEPENDENT_REVIEW_ONLY"
         and review["decision"] == "STATIONARY_LIVE_PASS"
         and review["motion_authorization"] == "NONE" and review["nav_goals"] == 0
         and review["residual"] == 0 and review["direct_velocity"] == 0
         and review["product_acceptance"] is False and review["goal_pass"] is False,
         "STATIONARY_REVIEW_SCOPE")
    for field in ("source_sha", "tested_source_sha", "reviewer_source"):
        need(HEX.fullmatch(review[field]), "STATIONARY_SOURCE")
    for field in ("archive_sha256", "terminal_sha256", "independent_review_sha256"):
        need(HASH.fullmatch(review[field]), "STATIONARY_DIGEST")
    teardown = review["teardown"]
    need(teardown["policy"] == POLICY and teardown["pass_gate"] is True
         and teardown["cleanup_proven"] is True and teardown["blocking"] == [],
         "STATIONARY_TERMINAL_HOLD")
    need(review["original_exit_code"] == 0 or
         (review["original_first_error"] == "RuntimeError('P3_SHUTDOWN_RED')"
          and teardown["waived"] and
          all(item.startswith("CRASH_OR_KILL:[gazebo-") for item in teardown["waived"])),
         "STATIONARY_FIRST_FAULT")
    ids = {key: review[key] for key in ("source_sha", "run_id", "claim_id", "job_id")}
    proof = dict(review_commit=review_commit, receipt_sha256=sha(raw),
                 review_sha256=review["independent_review_sha256"],
                 terminal_sha256=review["terminal_sha256"])
    return event("stationary", ids, proof, TEARDOWN_WAIT), review


def route_receipt_path(run):
    need(re.fullmatch(r"[0-9]{8}T[0-9]{6}Z-[0-9]+", run), "ROUTE_RUN_ID")
    return EVIDENCE + "route_" + run + "_terminal.json"


def prove_route(review_commit, raw, job_id, source, release):
    receipt = decode(raw)
    need(HEX.fullmatch(review_commit) and HEX.fullmatch(source)
         and release["scope"] == receipt["scope"] == ROUTE_SCOPE
         and release["run_id"] == receipt["run_id"]
         and release["i3_route"]["claim_id"] == receipt["claim_id"]
         and receipt["source_sha"] == source
         and re.fullmatch(r"job_[a-f0-9]+", job_id) and receipt["job_id"] == job_id
         and receipt["owner_acceptance"] == "HOLD" and receipt["product_acceptance"] is False
         and receipt["strict_b"] == "NOT_RUN" and receipt["cleanup_verified"] is True
         and receipt["archive_index_verified"] is True, "ROUTE_TERMINAL_IDENTITY")
    for key in ("archive_sha256", "terminal_sha256", "independent_review_sha256"):
        need(HASH.fullmatch(receipt[key]), "ROUTE_TERMINAL_DIGEST")
    green = receipt["result"] == "PASS"
    rtf = receipt["native_rtf"]
    need(type(receipt["exit_code"]) is int and receipt["result"] in ("PASS", "HOLD"),
         "ROUTE_RESULT")
    need((green and receipt["exit_code"] == 0 and receipt["first_fault"] is None
          and set(rtf) == {"TO_TABLE", "TO_RETURN", "TO_HOME", "ALL_ACTIVE"}
          and all(type(v) in (int, float) and math.isfinite(v) and v > 0 for v in rtf.values()))
         or (not green and rtf is None and isinstance(receipt["first_fault"], str)
             and 0 < len(receipt["first_fault"]) <= 512), "ROUTE_TERMINAL_RESULT")
    ids = {k: receipt[k] for k in ("source_sha", "run_id", "claim_id", "job_id")}
    proof = dict(review_commit=review_commit, receipt_sha256=sha(raw),
                 archive_sha256=receipt["archive_sha256"],
                 terminal_sha256=receipt["terminal_sha256"],
                 independent_review_sha256=receipt["independent_review_sha256"],
                 result=receipt["result"], first_fault=receipt["first_fault"], native_rtf=rtf)
    return event("route", ids, proof, ROUTE_PASS_NEXT if green else ROUTE_RED_NEXT)


def prove_component(run, source, job_rows, component, terminal):
    component_id, component_digest, files = component
    terminal_id, terminal_digest, terminal_files = terminal
    need(set(job_rows) == {"component", "terminal"}, "COMPONENT_JOB_SET")
    build, final = job_rows["component"], job_rows["terminal"]
    result = build["conclusion"]
    need(build["status"] == final["status"] == "completed"
         and result in ("success", "failure") and final["conclusion"] == "success",
         "COMPONENT_JOBS")
    need(set(terminal_files) == {"route.json"} and "result.json" in files,
         "COMPONENT_MEMBERS")
    raw, route_raw = files["result.json"], terminal_files["route.json"]
    expected = dict(stage="G01", source_sha=source, run_id=str(run),
                    dispatch_authorized=False, product_acceptance=False)
    need(decode(raw) == expected | dict(run_attempt="1", result=result,
         scope="MVP_G01_COMPONENT_NOT_PRODUCT_ACCEPTANCE"), "COMPONENT_RECEIPT")
    old_route = "READY_MVP_G01_NATIVE_RUNTIME_CI" if result == "success" else "ANALYZE_FIRST_RED"
    need(decode(route_raw) == expected | dict(
         attempt="1", receipt_sha256=sha(raw), next_work=old_route,
         scope="SAME_WORKFLOW_COMPONENT_TERMINAL_NOT_EXTERNAL_RESTART"), "TERMINAL_RECEIPT")
    if result == "success":
        for name in ("i3_live_route.log", "i3_live_no_goal.log", "i3_stationary_review.log",
                     "mvp_gazebo_teardown.log"):
            need(files.get(name, b"").rstrip().endswith(b"OK"), "I3_COMPONENT_TEST_LOG")
    proof = dict(attempt=1, component_job=build["id"], terminal_job=final["id"],
                 component_artifact_id=component_id, terminal_artifact_id=terminal_id,
                 component_zip_sha256=component_digest, terminal_zip_sha256=terminal_digest,
                 component_receipt_sha256=sha(raw), terminal_receipt_sha256=sha(route_raw),
                 conclusion=result, dispatch_authorized=False, product_acceptance=False)
    return event("component", dict(source_sha=source, run_id=run), proof,
                 CI_READY if result == "success" else CI_HOLD)


def collect_component(run, source_for):
    meta = read(f"actions/runs/{run}")
    source = meta["head_sha"]
    identity(meta, run, source, PRODUCT, COMPONENT_WORKFLOW, "push")
    snapshot = source_for(source)
    route = stage(snapshot)["integrated_route_wiring"]
    need(snapshot["next"] == dict(status=CI_WAIT, claim=None, job=None)
         and route["scope"] == ROUTE_SCOPE and route["actual_live"] == "NOT_RUN"
         and route["product_acceptance"] is False, "I3_COMPONENT_BINDING")
    receipt = read_json(COMPONENT_BUILD, source)
    need(receipt == route["local_component"] and receipt["cpp_release"] == "PASS"
         and receipt["source_sha"] == route["prepared_source_sha"]
         and HEX.fullmatch(receipt["source_sha"])
         and HASH.fullmatch(receipt["binary_sha256"]), "I3_LOCAL_BUILD_BINDING")
    need(meta["status"] == "completed", "COMPONENT_RUNNING")
    prepared = receipt["source_sha"]
    if prepared != source:
        changes = read("compare/" + prepared + "..." + source)
        need(changes["merge_base_commit"]["sha"] == prepared and changes["behind_by"] == 0
             and len(changes["files"]) < 300
             and {f["filename"] for f in changes["files"]}
             <= {PRODUCT_LEDGER, COMPONENT_BUILD, COMPONENT_REPORT}, "I3_BUILD_SOURCE_DRIFT")
    item = prove_component(run, source, jobs(run),
                           artifact(run, f"mvp-g01-component-{run}-1", max_members=64),
                           artifact(run, f"mvp-g01-terminal-{run}-1"))
    need(meta["conclusion"] == item["proof"]["conclusion"], "COMPONENT_CONCLUSION")
    return item


def add_event(ledger, item):
    journal = ledger.setdefault("i3_terminal_journal", {})
    key = item["event_id"]
    if key in journal:
        need(journal[key] == item, "I3_EVENT_CONFLICT")
        return False
    journal[key] = item
    return True


def product_transition(ledger, product_head, item, review=None, *, component_source=None):
    updated = copy.deepcopy(ledger)
    need(updated["branch"] == PRODUCT and updated["owner_acceptance"] == "HOLD"
         and updated["product_acceptance"] is False, "PRODUCT_SCOPE")
    if not add_event(updated, item):
        return ledger, "DUPLICATE_NOOP"
    current = updated["next"]
    prep = stage(updated)
    if item["kind"] == "component":
        # A prior stationary reconciliation can append only its journal record.
        same_state = component_source is not None and (
            {k: v for k, v in ledger.items() if k != "i3_terminal_journal"} ==
            {k: v for k, v in component_source.items() if k != "i3_terminal_journal"})
        need((product_head == item["source_sha"] or same_state) and
             current == dict(status=CI_WAIT, claim=None, job=None), "STALE_I3_CI")
        route = prep["integrated_route_wiring"]
        route["status"] = ("COMPONENT_CI_JOINED_ROUTE_ADMISSION_READY"
                           if item["next"] == CI_READY else "COMPONENT_CI_JOINED_RED")
        route["component_join"] = dict(source_sha=item["source_sha"], run_id=item["run_id"],
                                       **item["proof"], component_artifact_verified=True)
        updated["next"] = dict(status=item["next"], claim=None, job=None)
        return updated, "COMPONENT_JOINED"

    if item["kind"] == "route":
        claim = current.get("claim") or {}
        need(current["status"] == ROUTE_CLAIMED and claim.get("scope") == ROUTE_SCOPE
             and claim["id"] == item["claim_id"] and claim["run_id"] == item["run_id"]
             and current["job"] in (None, item["job_id"]), "STALE_ROUTE_CLAIM")
        route = prep["integrated_route_wiring"]
        route.update(actual_live=item["proof"]["result"], terminal_join=item)
        if item["proof"]["result"] == "PASS":
            updated["integrated_profile"]["native_ingress"] = "LIVE_ROUTE_DIAGNOSTIC_PASS"
        updated["next"] = dict(status=item["next"], claim=None, job=None)
        return updated, "ROUTE_TERMINAL_JOINED"

    need(item["kind"] == "stationary" and review is not None, "I3_TERMINAL_KIND")
    stationary = prep["stationary_wiring"]
    if stationary.get("actual") == review:
        # Preserve newer NEXT when importing a closure already published on product.
        need((current.get("claim") or {}).get("id") != item["claim_id"], "SEALED_BUT_ACTIVE")
        return updated, "STATIONARY_ALREADY_CLOSED"
    claim = current.get("claim") or {}
    need(current["status"] == STATIONARY_WAIT and claim.get("scope") == STATIONARY_SCOPE
         and claim["id"] == item["claim_id"] and claim["run_id"] == item["run_id"]
         and claim["tested_source_sha"] == review["tested_source_sha"]
         and current["job"] in (None, item["job_id"])
         and updated["policy"].get("gazebo_teardown") ==
         "OWNER_20261205_DIAGNOSTIC_ONLY_KEEP_OTHER_GATES", "STALE_STATIONARY_CLAIM")
    stationary.update(status="STATIONARY_LIVE_PASS_OWNER_TEARDOWN_POLICY",
                      actual_live="PASS", actual=review, actual_receipt=STATIONARY_RECEIPT,
                      live_dispatch_authorized=False)
    updated["integrated_profile"]["native_ingress"] = "STATIONARY_LIVE_PASS_FULL_ROUTE_PENDING"
    updated["next"] = dict(status=item["next"], claim=None, job=None)
    return updated, "STATIONARY_JOINED"


def controller_transition(plan, item, product_commit):
    need(plan["branch"] == CONTROLLER and plan["activation"] is False, "CONTROLLER_SCOPE")
    updated = copy.deepcopy(plan)
    mvp = updated["mvp_runtime_lightweight"]
    record = item | {"product_commit": product_commit}
    prior = mvp.get("i3_terminal_journal", {}).get(item["event_id"])
    if prior is not None:
        # The product head can advance after this event's commit.
        need({k: v for k, v in prior.items() if k != "product_commit"} == item,
             "I3_EVENT_CONFLICT")
        return plan
    if item["kind"] == "component":
        need(mvp["active_local_diagnostic"] is None
             and mvp["next"] in (TEARDOWN_WAIT, CI_WAIT), "STALE_CONTROLLER_CI")
        mvp["next"] = item["next"]
    elif item["kind"] == "route":
        active = mvp["active_local_diagnostic"] or {}
        need(active.get("scope") == ROUTE_SCOPE and all(
            active[k] == item[k] for k in ("claim_id", "run_id", "job_id", "source_sha")),
            "STALE_CONTROLLER_ROUTE")
        mvp["active_local_diagnostic"] = None
        mvp["next"] = item["next"]
    else:
        active = mvp["active_local_diagnostic"]
        if active is not None:
            need(active["scope"] == STATIONARY_SCOPE and
                 all(active[k] == item[k] for k in ("claim_id", "run_id", "job_id", "source_sha")),
                 "STALE_CONTROLLER_LOCAL")
            mvp["active_local_diagnostic"] = None
            mvp["next"] = item["next"]
        else:
            verified = mvp["i3_stationary_live_join"]
            need(verified["job_id"] == item["job_id"] and
                 verified["independent_review_sha256"] == item["proof"]["review_sha256"],
                 "STATIONARY_MIRROR_MISMATCH")
    add_event(mvp, record)
    return updated


def commit_product(parent, updated, item):
    need(head(PRODUCT) == parent, "STALE_PRODUCT")
    content = json.dumps(updated, ensure_ascii=False, indent=2) + "\n"
    base = read("git/commits/" + parent)["tree"]["sha"]
    entry = dict(path=PRODUCT_LEDGER, mode="100644", type="blob", content=content)
    tree = decode(api("git/trees", dict(base_tree=base, tree=[entry])))["sha"]
    commit = decode(api("git/commits", dict(tree=tree, parents=[parent],
                        message="docs(mvp): reconcile I3 terminal " + str(item["run_id"]))))["sha"]
    meta = read("commits/" + commit)
    need([p["sha"] for p in meta["parents"]] == [parent]
         and {f["filename"] for f in meta["files"]} == {PRODUCT_LEDGER}
         and remote_bytes(PRODUCT_LEDGER, commit) == content.encode(), "PRODUCT_COMMIT_DIFF")
    need(head(PRODUCT) == parent, "STALE_PRODUCT")
    api("git/refs/heads/" + PRODUCT, dict(sha=commit, force=False), method="PATCH")
    need(head(PRODUCT) == commit, "PRODUCT_HEAD_UPDATE")
    return commit


def recover(controller, product, item, review=None, *, publish_product, publish_controller,
            component_source=None):
    controller_head, plan = controller
    product_head, ledger = product
    updated, decision = product_transition(ledger, product_head, item, review,
                                           component_source=component_source)
    # Validate the mirror before writing product and reapply with its durable commit.
    controller_transition(plan, item, product_head)
    if updated != ledger:
        product_head = publish_product(product_head, updated, item)
    new_plan = controller_transition(plan, item, product_head)
    if new_plan != plan:
        controller_head = publish_controller(controller_head, new_plan, item)
    return dict(state=decision, event_id=item["event_id"], product_commit=product_head,
                controller_commit=controller_head, next=updated["next"]["status"],
                dispatch_authorized=False)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--component-run")
    p.add_argument("--review-commit")
    p.add_argument("--job-id")
    p.add_argument("--route-source")
    args = p.parse_args()
    pin, _, _ = context((RECEIVER,), ("workflow_dispatch",))
    need(read_json(I3_REGISTRY, pin) == dict(
        product_branch=PRODUCT, product_ledger=PRODUCT_LEDGER,
        accepted_events=["stationary", "component", "route"], controller_ledger_write=True,
        local_dispatch=False, ai=False, product_acceptance=False), "I3_REGISTRY_SCOPE")
    product_head = head(PRODUCT)
    review = None
    if args.component_run:
        need(args.review_commit is None and args.job_id is None and args.route_source is None,
             "I3_INPUT")
        item = collect_component(number(args.component_run),
                                 lambda source: read_json(PRODUCT_LEDGER, source))
    elif args.route_source:
        source, proof = args.route_source, args.review_commit or ""
        need(HEX.fullmatch(source) and HEX.fullmatch(proof) and args.job_id, "ROUTE_INPUT")
        committed = read("compare/" + source + "..." + proof)
        published = read("compare/" + proof + "..." + product_head)
        release = read_json(ROUTE_RELEASE, source)
        receipt_path = route_receipt_path(release["run_id"])
        need(committed["merge_base_commit"]["sha"] == source and committed["behind_by"] == 0
             and {f["filename"] for f in committed["files"]} == {receipt_path}
             and published["merge_base_commit"]["sha"] == proof and published["behind_by"] == 0,
             "ROUTE_REVIEW_ANCESTRY")
        item = prove_route(proof, remote_bytes(receipt_path, proof), args.job_id, source, release)
    else:
        proof_pin = args.review_commit or ""
        need(HEX.fullmatch(proof_pin) and args.job_id, "I3_INPUT")
        trusted = read("compare/" + proof_pin + "..." + product_head)
        need(trusted["merge_base_commit"]["sha"] == proof_pin and trusted["behind_by"] == 0,
             "STATIONARY_REVIEW_ANCESTRY")
        item, review = prove_stationary(proof_pin, remote_bytes(STATIONARY_RECEIPT, proof_pin),
                                        args.job_id)
        original = read_json(PRODUCT_LEDGER, item["source_sha"])["next"]
        claim = original.get("claim") or {}
        need(original["status"] == STATIONARY_WAIT and claim.get("scope") == STATIONARY_SCOPE
             and claim["id"] == item["claim_id"] and claim["run_id"] == item["run_id"]
             and claim["tested_source_sha"] == review["tested_source_sha"],
             "STATIONARY_ORIGINAL_CLAIM")
    old = remote_bytes(PLAN, pin)
    ledger = read_json(PRODUCT_LEDGER, product_head)
    component_source = None
    if (item["kind"] == "component" and product_head != item["source_sha"]
            and item["event_id"] not in ledger.get("i3_terminal_journal", {})):
        source = item["source_sha"]
        history = read("compare/" + source + "..." + product_head)
        need(history["merge_base_commit"]["sha"] == source and history["behind_by"] == 0
             and {f["filename"] for f in history["files"]} == {PRODUCT_LEDGER},
             "I3_COMPONENT_CODE_DRIFT")
        component_source = read_json(PRODUCT_LEDGER, source)

    def publish_controller(parent, updated, entry):
        name = BASE + "MVP_LEVEL5_I3_" + str(entry["run_id"]) + "_EDU_KO.md"
        body = ("# MVP I3 종료 증거 JOIN\n\n"
                "제품 원장과 Level 5 원장에 동일한 종료 이벤트를 기록했습니다.\n\n"
                + "\x60\x60\x60json\n" + canonical(entry).decode() + "\n\x60\x60\x60\n")
        return atomic_report(parent, old, updated, name, body)

    result = recover((pin, decode(old)), (product_head, ledger),
                     item, review, publish_product=commit_product,
                     publish_controller=publish_controller, component_source=component_source)
    save("mvp-i3-terminal.json", result)


if __name__ == "__main__":
    main()
