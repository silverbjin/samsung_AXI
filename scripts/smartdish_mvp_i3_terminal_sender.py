"""Send a verified WSL2 terminal proof to the existing Level 5 I3 receiver."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import subprocess
import time

from smartdish_mvp_ci_relay import (
    CONTROLLER, HEX, RECEIVER, REPO, api, artifact, decode, head, identity, need, read,
)
from smartdish_mvp_i3_terminal import ROUTE_RELEASE, prove_route, route_receipt_path
from smartdish_qw_copilot_reconcile import remote_bytes
from smartdish_qw_local_spool import atomic_json, file_sha


def prepare(source, proof, job, root):
    need(HEX.fullmatch(source) and HEX.fullmatch(proof), "SOURCE_PIN")
    release = decode(remote_bytes(ROUTE_RELEASE, source))
    evidence = remote_bytes(route_receipt_path(release["run_id"]), proof)
    event = prove_route(proof, evidence, job, source, release)
    row = decode(evidence)
    stage = root / ("mvp-ecm-" + event["run_id"])
    for name, digest in (("terminal_receipt.json", row["terminal_sha256"]),
                         ("independent_live_review.json", row["independent_review_sha256"])):
        path = stage / name
        need(path.is_file() and not path.is_symlink() and file_sha(path) == digest,
             "LOCAL_TERMINAL_PROOF")
    terminal = decode((stage / "terminal_receipt.json").read_bytes())
    need(terminal["run_id"] == event["run_id"] and terminal["source_sha"] == source
         and terminal["exit_code"] == row["exit_code"], "LOCAL_TERMINAL_BINDING")
    return event


def matching(event, controller):
    workflow = RECEIVER.rsplit("/", 1)[1]
    page = read(f"actions/workflows/{workflow}/runs?head_sha={controller}"
                "&event=workflow_dispatch&per_page=100")
    need(page["total_count"] == len(page["workflow_runs"]), "RELAY_RUN_PAGE")
    title = "MVP I3 terminal " + event["job_id"]
    matches = [r for r in page["workflow_runs"] if r["display_title"] == title]
    need(len(matches) <= 1, "RELAY_RUN_AMBIGUOUS")
    if matches:
        r = matches[0]
        identity(r, r["id"], controller, CONTROLLER, RECEIVER, "workflow_dispatch")
        return r
    return None


def deliver(event, controller, spool, seconds=120):
    need(HEX.fullmatch(controller), "CONTROLLER_PIN")
    key = event["event_id"]
    pending = spool / (key + ".json")
    lock = os.open(spool / (key + ".lock"), os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        record = dict(event_id=key, source_sha=event["source_sha"],
                      proof=event["proof"]["review_commit"], controller=controller)
        if pending.exists():
            need(not pending.is_symlink() and pending.is_file(), "SPOOL_RECORD")
            stored = decode(pending.read_bytes())
            need(all(stored[k] == v for k, v in record.items()), "SPOOL_CONFLICT")
            if stored.get("ack_run"):
                return stored | {"state": "ACK_ALREADY_STORED"}
        else:
            # An existing run at this exact controller pin is recovered without POST.
            r = matching(event, controller)
            if r is None:
                need(head(CONTROLLER) == controller, "STALE_CONTROLLER")
                # A crash or lost response after this write is reconciled by lookup.
                # A second POST is deliberately withheld while the first is uncertain.
                atomic_json(pending, record | {"state": "DISPATCH_PENDING"})
                api("actions/workflows/" + RECEIVER.rsplit("/", 1)[1] + "/dispatches",
                    dict(ref=CONTROLLER, inputs=dict(producer_kind="mvp_i3_terminal",
                        producer_sha=event["source_sha"], receipt_event_id=event["job_id"],
                        receipt_commit=record["proof"])))
            else:
                atomic_json(pending, record | {"state": "DISPATCH_RECOVERED"})
        deadline = time.monotonic() + seconds
        while True:
            r = matching(event, controller)
            if r and r["status"] == "completed":
                need(r["conclusion"] == "success", "RELAY_COMPLETED_FAILED")
                run = r["id"]
                _, digest, members = artifact(run, f"mvp-i3-terminal-{run}")
                need(set(members) == {"mvp-i3-terminal.json"}, "RELAY_ACK_MEMBER")
                ack = decode(members["mvp-i3-terminal.json"])
                need(ack["event_id"] == key and ack["dispatch_authorized"] is False
                     and ack["state"] in ("DUPLICATE_NOOP", "ROUTE_TERMINAL_JOINED"),
                     "RELAY_ACK_IDENTITY")
                result = record | dict(state="ACK_STORED", ack_run=run, ack_zip_sha256=digest,
                                       receiver_state=ack["state"], next=ack["next"])
                atomic_json(pending, result)
                return result
            if time.monotonic() >= deadline:
                return record | {"state": "WAIT_RELAY_ACK", "run": r["id"] if r else None}
            time.sleep(4)
    finally:
        os.close(lock)


def main():
    parser = argparse.ArgumentParser()
    for name in ("source", "proof", "job", "controller"):
        parser.add_argument("--" + name, required=True)
    a = parser.parse_args()
    need(os.geteuid() != 0 and os.uname().nodename.lower() == "desktop-edhhfag"
         and os.environ.get("WSL_DISTRO_NAME") == "Ubuntu-24.04", "HOST_SCOPE")
    root = Path.home() / ".local/state/smartdish-rtf-stage-evidence"
    spool = root / "mvp-i3-route-relay"
    spool.mkdir(mode=0o700, exist_ok=True)
    need(not spool.is_symlink() and spool.is_dir() and spool.stat().st_uid == os.getuid()
         and spool.stat().st_mode & 0o077 == 0, "SPOOL_PERMISSIONS")
    event = prepare(a.source, a.proof, a.job, root)
    try:
        result = deliver(event, a.controller, spool)
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
        result = {"state": "RECONCILE_REQUIRED", "event_id": event["event_id"]}
    print(json.dumps(result))
    return 0 if result["state"] in ("ACK_STORED", "ACK_ALREADY_STORED") else 3


if __name__ == "__main__":
    raise SystemExit(main())
