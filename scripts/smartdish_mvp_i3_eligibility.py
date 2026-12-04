"""Bind I3 isolated leg receipts for eligibility to prepare a live qualification.
This module does not grant motion or activate a product receiver.
"""
import hashlib,json,re
from pathlib import Path

SOURCE="33ef19193dac0543bd9e43da4f3b10eea8759a1d"
COUNTS={"TO_TABLE":89740,"TO_RETURN":206771,"TO_HOME":122594}
CLAIMS={"TO_TABLE":"MVP_I3_SETTLE_TABLE_33ef191_306023","TO_RETURN":"MVP_I3_SETTLE_33ef191_306023","TO_HOME":"MVP_I3_SETTLE_HOME_33ef191_306023"}
RETURN_SHA="f263a2599f9a3fe259f488f1ed3beae42bbdf00bbd839f231ea3aa642708458d"
HEX=re.compile("[a-f0-9]{64}")
def need(ok,why):
    if not ok:raise ValueError("I3_ELIGIBILITY_"+why)
def combine(entries):
    need(set(entries)==set(COUNTS),"LEGS")
    hashes={}
    for leg,entry in entries.items():
        digest,review=entry
        need(isinstance(digest,str) and HEX.fullmatch(digest) and digest not in hashes.values(),"REVIEW_SHA")
        need(review["scope"]=="I3_ISOLATED_DDS_INDEPENDENT_REVIEW_ONLY" and review["source_sha"]==SOURCE and review["claim_id"]==CLAIMS[leg] and review["leg"]==leg,"IDENTITY")
        need(review["zero_loss"] is True and review["records"]==COUNTS[leg] and review["settle_elapsed_s"]>=.25,"RESULT")
        need(review["product_acceptance"] is False and review["motion_authorization"]=="NONE" and review["live_safety"]=="NOT_RUN","AUTHORITY")
        need(all(isinstance(review[k],str) and HEX.fullmatch(review[k]) for k in ("terminal_sha256","trace_sha256")),"RAW_BINDING")
        hashes[leg]=digest
    need(hashes["TO_RETURN"]==RETURN_SHA,"RETURN_REUSE")
    return dict(scope="I3_ISOLATED_ALL_LEGS_ELIGIBILITY_ONLY",source_sha=SOURCE,review_sha256=hashes,records=sum(COUNTS.values()),isolated_transport="PASS",next="PREPARE_EXACT_MVP_LIVE_ADMISSION",live_safety="NOT_RUN",product_acceptance=False,motion_authorization="NONE")
def load_verified(path,digest):
    p=Path(path);need(p.is_file() and not p.is_symlink(),"FILE")
    b=p.read_bytes();need(hashlib.sha256(b).hexdigest()==digest,"HASH")
    return digest,json.loads(b)
