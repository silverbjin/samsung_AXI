#!/usr/bin/env python3
"""Read-only three-arm matched collision comparison, never product authority."""
import argparse,csv,hashlib,json,pathlib,statistics,xml.etree.ElementTree as ET
from smartdish_mvp_i5_full_owner_review import verify_archive,need,sha
from smartdish_mvp_i5_bullet_owner_review import routes,strict_physics,support
from smartdish_qw_to_return_p3_gate import geometry_match
from smartdish_mvp_i5_dds_cross_review import inspect
LEGS=("TO_TABLE","TO_RETURN","TO_HOME")
HOME=pathlib.Path.home()
DATA=HOME/".local/state/smartdish-e-product"
STATE=HOME/".local/state/smartdish-rtf-stage-evidence"
ARMS=(
 ("ode","0966379b334ebf49497af0bdad3d7617a7f8d4bc","20261205T133630Z-424","i5-ode-matched-terminal-"),
 ("bullet","3f7f880ff6376f78bfc8b687895d996e87d0b508","20261205T104208Z-422","i5-dds-d02-terminal-"),
 ("bullet","a1a84c78386deb81bff1d3867cd38b7da7aca9c5","20261205T105924Z-423","i5-dds-d03-terminal-"),
)
STATIC=("static/world.sdf","static/geometry.json","static/live_bridge.yaml","static/live_nav2.yaml","static/transfer_robot.sdf","static/localization.yaml","static/localization.pgm","static/candidate.pgm","i5_server_probe/probe.cpp")
def js(p):return json.loads(p.read_text())
def norm(p,source,run,detector):
    if p.suffix==".pgm":return sha(p)
    s=p.read_text().replace(str(DATA/source),"$PINROOT").replace(run,"$RUN")
    if p.name=="world.sdf":
        e=ET.fromstring(s);d=e.find("world/physics/dart/collision_detector")
        need(d is not None and d.text==detector,"world detector")
        need(e.findtext("world/physics/max_step_size")=="0.001","step")
        d.text="$DETECTOR";s=ET.tostring(e,encoding="unicode")
    return hashlib.sha256(s.encode()).hexdigest()
def contacts(p,phases,detector):
    f=p/"trace.contacts.tsv";ph=next(p.glob("trace.physics.*.tsv"))
    with f.open() as s:rows=list(csv.DictReader(s,delimiter="\t"))
    need(rows and all(None not in x and all(v is not None for v in x.values()) for x in rows),"contact trace integrity")
    need(all(x["detector"]==detector and int(x["max_contacts"])==10000 and int(x["seq"])==100*i for i,x in enumerate(rows,1)),"actual detector and sequence")
    by={int(x["seq"]):x for x in rows};rr={k:[] for k in phases}
    with ph.open() as s:
        for x in csv.DictReader(s,delimiter="\t"):
            if None in x or any(v is None for v in x.values()):continue
            seq=int(x["world_seq"]);t=int(x["sim_ns"])
            if seq%100:continue
            for k,v in phases.items():
                if v["lo"]<=t<=v["hi"]:
                    need(seq in by,"contact sample coverage");rr[k].append(by[seq])
    return {k:dict(samples=len(v),support_connected_samples=sum(support(x) for x in v),contact_count_mean=statistics.mean(int(x["contacts"]) for x in v),max_penetration_m=max(float(x["max_penetration_m"]) for x in v)) for k,v in rr.items()}
def aggregate(p):return sum(x["hi"]-x["lo"] for x in p.values())/sum(x["native_real_ns"] for x in p.values())
def main():
    a=argparse.ArgumentParser();a.add_argument("--out",required=True,type=pathlib.Path);z=a.parse_args();need(not z.out.exists(),"output exists")
    arms=[];geoms=[]
    for det,source,run,pre in ARMS:
        root=DATA/source/"runs"/run/"a04_live";s=root/"session";w=STATE/(pre+run)
        review=js(w/"review.json");ev=js(s/"evidence.json");p=review["phases"]
        need(review["source_sha"]==source and review["run_id"]==run and review["review"]=="PASS_DIAGNOSTIC_PHASE_JOIN" and set(p)==set(LEGS),"phase identity")
        need(review["route_status"]==["SUCCEEDED"]*3 and review["raw_stop_review"]["verdict"]=="RAW_STOP_DWELL_REPLAY_PASS","route stop")
        need(ev["navigate_to_pose_goals_sent"]==3 and ev["velocity_commands_published"]==0 and ev["moving"]["nav_quiescent"] is True,"motion")
        probe=s/"i5_server_probe";selected=[s/n for n in STATIC]+[s/"evidence.json",s/"ecm_ticks.tsv",s/"ecm_pairs.tsv",s/"raw_stop/nav_events.jsonl",s/"mvp_stop_odom_ingress_receipt.json",s/"i5_dds_boundary.json",probe/"trace.contacts.tsv",*probe.glob("trace.physics.*.tsv")]
        h,hashes=verify_archive(root,root.parent/"a04-live.tar.gz",root.parent/"a04-live.tar.gz.sha256",selected)
        need(h==review["archive_sha256"],"archive identity")
        x=js(s/"mvp_stop_odom_ingress_receipt.json");need(x["requested_reliability"]=="RELIABLE" and x["reported_lost"]==0 and x["overflow_rejected"]==0 and x["discarded_after_fault"]==0 and x["callback_accounting_exact"],"STOP reliable")
        c=contacts(probe,p,det);need(all(x["samples"]>=10 for x in c.values()) and c["TO_RETURN"]["samples"]==c["TO_RETURN"]["support_connected_samples"],"contact support")
        phy=strict_physics(root,ev,HOME/"samsung_AXI_e_product_recovery"/source);need(phy["strict_result"]["pass"],"physical derivative")
        if det=="ode":
            cross=inspect(root,root.parent/"a04-live.tar.gz",root.parent/"a04-live.tar.gz.sha256",review,source,run)
        else:
            cross=js(w/"cross_review.json")
        need(cross["archive_sha256"]==h and cross["source_sha"]==source and cross["run_id"]==run and all(v is True for v in cross["checks"].values()),"DDS cross review")
        geoms.append(routes(s/"ecm_ticks.tsv",p))
        arms.append(dict(detector=det,source_sha=source,run_id=run,archive_sha256=h,review_sha256=sha(w/"review.json"),terminal=review["terminal"],first_error=review["first_error"],static_hashes={n:norm(s/n,source,run,det) for n in STATIC},raw_hashes=hashes,dds_cross=cross,physical=phy,contacts=c,native_rtf=aggregate(p),phases={k:{j:x[j] for j in ("native_rtf","main_cpu_us","physics_cpu_us","solver_cpu_us","world_cpu_us","raw_wall_us","native_real_ns","hi","lo","native_samples")} for k,x in p.items()}))
    a,b,c=arms;need(a["static_hashes"]==b["static_hashes"]==c["static_hashes"],"normalized static fingerprints")
    comparisons=[]
    for i,x in enumerate(arms[1:],1):
        p={k:geometry_match(geoms[0][k],geoms[i][k]) for k in LEGS}
        comparisons.append(dict(run_id=x["run_id"],route_match=p,all_routes_matched=all(v["matched"] for v in p.values()),delta_all_active_pp=100*(x["native_rtf"]-a["native_rtf"]),phases={k:dict(delta_rtf_pp=100*(x["phases"][k]["native_rtf"]-a["phases"][k]["native_rtf"]),solver_reduction_pct=100*(1-x["phases"][k]["solver_cpu_us"]/a["phases"][k]["solver_cpu_us"]),physics_reduction_pct=100*(1-x["phases"][k]["physics_cpu_us"]/a["phases"][k]["physics_cpu_us"])) for k in LEGS}))
    drift=100*abs(b["native_rtf"]-c["native_rtf"]);ok=all(x["all_routes_matched"] and x["delta_all_active_pp"]>0 and x["phases"]["TO_RETURN"]["delta_rtf_pp"]>3 for x in comparisons) and drift<=3
    out=dict(scope="MATCHED_ODE_ONE_BULLET_TWO_ACTUAL_DIAGNOSTIC_NOT_FORMAL_BAAB",decision="BULLET_MATCHED_EFFECT_OBSERVED" if ok else "HOLD_OR_SUBTHRESHOLD",arms=arms,comparisons=comparisons,bullet_repeat_drift_pp=drift,normalized_fingerprints_equal=True,formal_physical="HOLD",owner_acceptance="HOLD",product_acceptance=False,goal_pass=False)
    z.out.write_text(json.dumps(out,indent=2,allow_nan=False)+"\n")
    print(json.dumps({k:v for k,v in out.items() if k!="arms"}));print("RTF",[(x["run_id"],x["native_rtf"],x["terminal"]["exit_code"]) for x in arms]);print("SHA",sha(z.out))
if __name__=="__main__":main()
