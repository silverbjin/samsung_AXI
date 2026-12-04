"""Same-configuration depth16 isolated evidence gate; no live authorization."""
import math,re
SOURCE="3883423cf6061407a39b79aab525b16a0e1c1cf5"
BINARY="f9d81fae1570bae2bad61784aa020a9e934df2a71eebc5e1592b55eeda8dfe25"
COUNTS={"TO_TABLE":89740,"TO_RETURN":206771,"TO_HOME":122594}
HEX=re.compile("[a-f0-9]{64}")
def need(ok,reason):
    if not ok:raise ValueError("I3_DEPTH16_ELIGIBILITY_"+reason)
def combine(entries,claims):
    need(set(entries)==set(claims)==set(COUNTS),"LEGS")
    need(len(set(claims.values()))==3 and claims["TO_TABLE"]=="MVP_I3_DEPTH16_TABLE_3883423_306023","CLAIMS")
    hashes={}
    for leg,(digest,v) in entries.items():
        need(isinstance(digest,str) and HEX.fullmatch(digest) and digest not in hashes.values(),"RECEIPT")
        need(v["scope"]=="I3_ISOLATED_DDS_INDEPENDENT_REVIEW_ONLY" and v["leg"]==leg and v["claim_id"]==claims[leg] and v["source_sha"]==SOURCE,"IDENTITY")
        need(v.get("diagnostic_depth")==16 and v.get("binary_sha256")==BINARY,"CONFIGURATION")
        elapsed=v["settle_elapsed_s"]
        need(v["zero_loss"] is True and v["records"]==COUNTS[leg] and math.isfinite(elapsed) and elapsed>=.25,"RESULT")
        need(v["product_acceptance"] is False and v["motion_authorization"]=="NONE" and v["live_safety"]=="NOT_RUN","AUTHORITY")
        need(all(isinstance(v[k],str) and HEX.fullmatch(v[k]) for k in ("terminal_sha256","trace_sha256")),"RAW_BINDING")
        hashes[leg]=digest
    return dict(scope="I3_ISOLATED_DEPTH16_ALL_LEGS_ONLY",source_sha=SOURCE,binary_sha256=BINARY,diagnostic_depth=16,review_sha256=hashes,records=sum(COUNTS.values()),isolated_transport="PASS",live_safety="NOT_RUN",product_acceptance=False,motion_authorization="NONE")
