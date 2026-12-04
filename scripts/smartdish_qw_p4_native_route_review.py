"""Matched current-environment Native route comparison; no product acceptance."""
import argparse,json,math
from smartdish_qw_to_return_p3_review import archive
from smartdish_qw_to_return_p3_gate import geometry_match,FINGERPRINT_KEYS
from smartdish_qw_p4_mppi import WINDOWS
def need(ok,code):
    if not ok:raise ValueError("P4_NATIVE_ROUTE_"+code)
def compare(a,b):
    need(a["source_sha"]==b["source_sha"] and a["run_id"]!=b["run_id"] and a["goal_uuid"]!=b["goal_uuid"] and a["native_mode"]=="A_PYTHON" and b["native_mode"]=="B_NATIVE","IDENTITY")
    for r in (a,b):
        need(r["scope"]=="P4_INDEPENDENT_NATIVE_LOADED_ROUTE_DIAGNOSTIC" and r["mode"]=="LOADED" and r["product_acceptance"] is False and r["goal_pass"] is False and r["ai_enabled"] is False and r["direct_velocity_commands"]==0 and r["stop_review"]=="RAW_STOP_DWELL_REPLAY_PASS" and r["physical_review"]=="P3_ECM_ROUTE_PASS" and r["safety_review"]=="P3_SAFETY_CHAIN_PASS","SAFETY")
        need(set(r["all_metrics"])==set(WINDOWS),"WINDOWS")
        for m in r["all_metrics"].values():need(m["samples"]>=80 and .95<=m["native_real_to_steady"]<=1.05 and math.isfinite(m["native_rtf"]) and m["native_rtf"]>0,"METRIC")
    need(set(a["fingerprint"])==set(FINGERPRINT_KEYS) and a["fingerprint"]==b["fingerprint"],"FINGERPRINT")
    g=geometry_match(a["route"],b["route"]);delta={k:(b["all_metrics"][k]["native_rtf"]-a["all_metrics"][k]["native_rtf"])*100 for k in WINDOWS}
    decision="HOLD_ROUTE_MISMATCH" if not g["matched"] else "HOLD_OTHER_WINDOW_REGRESSION" if any(v < -3 for k,v in delta.items() if k!="TO_RETURN") else "CANDIDATE_EFFECT_REQUIRES_REPEAT" if delta["TO_RETURN"]>=3 else "SUBTHRESHOLD_PARK"
    return dict(scope="P4_NATIVE_MATCHED_ROUTE_DIAGNOSTIC",geometry=g,delta_pp=delta,decision=decision,rtf80_measured=all(b["all_metrics"][k]["native_rtf"]>=.8 for k in WINDOWS),product_acceptance=False,goal_pass=False)
def main():
    p=argparse.ArgumentParser();p.add_argument("--pin",required=True);p.add_argument("--a",required=True);p.add_argument("--b",required=True);x=p.parse_args()
    a=archive(x.pin,x.a,"B1_LOADED",native=True);b=archive(x.pin,x.b,"B1_LOADED",native=True)
    print(json.dumps(dict(arms=[a,b],comparison=compare(a,b)),allow_nan=False))
if __name__=="__main__":main()
