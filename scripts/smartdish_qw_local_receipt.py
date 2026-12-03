"""Atomic launcher receipt and fail-closed orphan inspection. No motion authority."""
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from smartdish_qw_copilot_scope import HEX, require
from smartdish_qw_local_spool import atomic_json, file_sha

RUN=re.compile(r"[0-9]{8}T[0-9]{6}Z-[0-9]+")
START="start_receipt.json"
TERMINAL="terminal_receipt.json"

def identity(pin,run):
    require(type(pin) is str and HEX.fullmatch(pin) and type(run) is str and RUN.fullmatch(run),"IDENTITY")

def read(path):
    require(path.is_file() and not path.is_symlink(),"RECEIPT_FILE")
    return json.loads(path.read_text(encoding="utf-8"))

def same(r,pin,run):
    require(r.get("source_sha")==pin and r.get("run_id")==run,"RECEIPT_IDENTITY")

def start(state,pin,run):
    identity(pin,run);state=Path(state)
    require(state.is_dir() and not state.is_symlink(),"STATE_DIR")
    require(not (state/START).exists() and not (state/START).is_symlink()
            and not (state/TERMINAL).exists() and not (state/TERMINAL).is_symlink(),"START_ALREADY_EXISTS")
    r=dict(source_sha=pin,run_id=run,started_at=datetime.now(timezone.utc).isoformat(),
           launcher_pid=os.getpid(),scope="LOCAL_RUNTIME_PENDING",product_acceptance=False)
    atomic_json(state/START,r)
    return r

def finish(state,pin,run,rc,consent):
    identity(pin,run);state=Path(state)
    same(read(state/START),pin,run)
    require(type(rc) is int and -255<=rc<=255 and type(consent) is bool,"TERMINAL_FIELDS")
    # Preserve the existing legacy terminal schema exactly.
    r=dict(source_sha=pin,run_id=run,exit_code=rc,consent_entered=consent,owner_acceptance="HOLD")
    p=state/TERMINAL
    if p.exists() or p.is_symlink():
        require(read(p)==r,"TERMINAL_CONFLICT")
    else:atomic_json(p,r)
    return r

def inspect(state,pin,run,independent_idle=False):
    identity(pin,run);state=Path(state)
    require(type(independent_idle) is bool,"IDLE_FLAG")
    require(state.is_dir() and not state.is_symlink(),"STATE_DIR")
    same(read(state/START),pin,run)
    p=state/TERMINAL
    if not p.exists() and not p.is_symlink():
        return dict(status="HOLD_MISSING_TERMINAL" if independent_idle else "HOLD_RUNTIME_UNRESOLVED",
                    dispatch_authorized=False,product_acceptance=False)
    r=read(p);same(r,pin,run)
    require(set(r)=={"source_sha","run_id","exit_code","consent_entered","owner_acceptance"}
            and type(r["exit_code"]) is int and -255<=r["exit_code"]<=255
            and type(r["consent_entered"]) is bool and r["owner_acceptance"]=="HOLD","TERMINAL_SCHEMA")
    return dict(status="TERMINAL_PRESENT_PENDING_RAW_JOIN",receipt_sha256=file_sha(p),
                exit_code=r["exit_code"],dispatch_authorized=False,product_acceptance=False)

def enqueue_terminal(spool,state,event,archive):
    """Only a supplied independently bound envelope is accepted. No QA decision."""
    state=Path(state);pin,run=event["source_sha"],event["run_id"]
    r=inspect(state,pin,run)
    require(r["status"]=="TERMINAL_PRESENT_PENDING_RAW_JOIN","NO_TERMINAL")
    require(event["receipt_sha256"]==r["receipt_sha256"] and
            event["exit_code"]==r["exit_code"],"ENVELOPE_RECEIPT_MISMATCH")
    return spool.enqueue(event,archive,state/TERMINAL)
