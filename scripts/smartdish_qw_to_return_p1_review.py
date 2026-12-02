#!/usr/bin/env python3
"""Independent P1 evidence intake; no motion, no final B acceptance."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import xml.etree.ElementTree as ET

ARMS=("B1_LOADED","A1_EMPTY","A2_EMPTY","B2_LOADED")
PIN="72f660d20bea98d4ff57dbacf289123d42807d35"
NS=10**9
def need(ok,code):
    if not ok:raise ValueError(code)

def digest(p):
    with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()

def up(x,y,z,w):
    return (2*(x*z+w*y),2*(y*z-w*x),1-2*(x*x+y*y))

def review(d,receipt,*,source=PIN,pose_transport=True):
    need(receipt["source_sha"]==source and receipt["goal_count"]==0 and receipt["motion_authorization"]=="NONE" and receipt["product_acceptance"] is False,"SCOPE")
    actual={p.name for p in d.iterdir() if p.is_file()}
    need(actual==set(receipt["files"]),"FILE_SET")
    for name,h in receipt["files"].items():need(digest(d/name)==h,"FILE_HASH_"+name)
    w=ET.parse(d/"world.sdf")
    obs=[x for x in w.getroot().iter("plugin") if x.get("name")=="smartdish::A04Observer"]
    need(len(obs)==1 and obs[0].findtext("pose_transport_diagnostics")==str(pose_transport).lower(),"OBS_POLICY")
    obs[0].find("output").text="NORMALIZED"
    obs[0].find("pose_transport_diagnostics").text="true"
    world_digest=hashlib.sha256(ET.tostring(w.getroot())).hexdigest()
    need("[GUI]" in (d/"sim.log").read_text(errors="replace"),"GUI_UNPROVEN")
    m=receipt["rtf"];rows=[json.loads(l) for l in (d/"stats.jsonl").read_text().splitlines()]
    selected=[x for x in rows if m["start_ns"]<=x["steady_ns"]<=m["end_ns"]]
    need(len(selected)==m["samples"]>=80,"SAMPLES")
    a,b=selected[0],selected[-1]
    ds=b["sim_ns"]-a["sim_ns"];dr=b["real_ns"]-a["real_ns"];dw=b["steady_ns"]-a["steady_ns"]
    need(ds>=20*NS and dr>0 and dw>0 and .95<=dr/dw<=1.05,"CLOCK")
    need(all(not x["paused"] for x in selected) and all(0<y["steady_ns"]-x["steady_ns"]<=NS and y["sim_ns"]>=x["sim_ns"] and y["real_ns"]>x["real_ns"] for x,y in zip(selected,selected[1:])),"STATS_SEQUENCE")
    need(math.isclose(ds/dr,m["native_rtf"],rel_tol=1e-12),"RTF_REPLAY")
    lo,hi=a["sim_ns"],b["sim_ns"]
    need(receipt["sim_bounds"]==[lo,hi],"BOUNDS")
    tray=set();ground=set()
    with (d/"ecm_pairs.tsv").open() as f:
        for r in csv.DictReader(f,delimiter="\t"):
            n=r["name1"]+" "+r["name2"]
            target=tray if "smartdish_product_tray" in n and "smartdish_product_dish" in n else ground if "floor::" in n and "waffle_pi::" in n else None
            if target is not None:target.update([r["id1"]+":"+r["id2"],r["id2"]+":"+r["id1"]])
    n=0;g=0;s=0;prev=None;first=None;last=None;ids=None;origin=None;bad=[];max_drift=max_turn=max_center=max_tilt=max_z=0.
    loaded=receipt["loaded"]
    with (d/"ecm_ticks.tsv").open() as f:
        need(len(next(f).split("\t"))==38,"HEADER")
        for line_no,line in enumerate(f,2):
            v=line.rstrip("\n").split("\t")
            if len(v)!=38 or not line.endswith("\n"):
                t=int(v[0]) if v[0].isdigit() else None
                need(t is not None and t>hi,"MALFORMED_WINDOW")
                bad.append({"line":line_no,"sim_ns":t,"fields":len(v)});continue
            t=int(v[0])
            if t<lo or t>hi:continue
            need(prev is None or t-prev==1_000_000,"ECM_GAP")
            if first is None:first=t
            prev=t;last=t;n+=1
            ident=tuple(int(v[i]) for i in (6,14,22,30))
            if ids is None:ids=ident
            need(ids==ident and ident[0]>0 and (len(set(ident))==4 and all(x>0 for x in ident) if loaded else ident[1:]==(0,0,0)),"IDS")
            rp=tuple(map(float,v[7:10]));rq=tuple(map(float,v[10:14]));ru=up(*rq)
            if origin is None:origin=(rp,rq)
            max_drift=max(max_drift,math.dist(rp,origin[0]))
            max_turn=max(max_turn,2*math.acos(min(1.,abs(sum(x*y for x,y in zip(rq,origin[1]))))))
            pairs=set(v[5].split(";"));g+=bool(ground & pairs);s+=bool(tray & pairs)
            if loaded:
                for i,j in enumerate((14,22,30)):
                    delta=[float(v[j+k])-rp[k-1] for k in (1,2,3)]
                    h=sum(x*y for x,y in zip(delta,ru))
                    center=math.sqrt(max(0.,sum(x*x for x in delta)-h*h))
                    tilt=math.acos(max(-1.,min(1.,sum(x*y for x,y in zip(up(*map(float,v[j+4:j+8])),ru)))))
                    max_center=max(max_center,center);max_tilt=max(max_tilt,tilt);max_z=max(max_z,abs(h-(.445+.037*(i+.5))))
    need(first==lo and last==hi and n==(hi-lo)//1_000_000+1 and g==n and s==(n if loaded else 0),"SUPPORT_COVERAGE")
    need(max_drift<=.01 and max_turn<=.02 and max_center<=.015 and max_tilt<=.035 and max_z<=.02,"PHYSICS_LIMIT")
    need(receipt["physics"]["steps"]==n and receipt["physics"]["tray_steps"]==s and receipt["physics"]["malformed_after_window"]==bad,"RECEIPT_REPLAY")
    need(receipt["stop_ack"] and receipt["idle_after"] and not receipt["cleanup_escalated"],"TERMINAL_DIAGNOSTIC_SCOPE")
    return {"arm":receipt["arm"],"native_rtf":ds/dr,"samples":len(selected),"sim_s":ds/NS,"ecm_steps":n,"ground_steps":g,"tray_steps":s,"max_drift_m":max_drift,"max_center_m":max_center,"max_tilt_rad":max_tilt,"max_z_error_m":max_z,"malformed_after_window":bad,"file_count":len(actual),"normalized_world_sha256":world_digest,"shutdown_clean":receipt["shutdown_clean"],"product_acceptance":False}

def main():
    p=argparse.ArgumentParser();p.add_argument("root",type=Path);a=p.parse_args()
    state=json.loads((a.root/"state.json").read_text())
    need(state["source_sha"]==PIN and state["product_acceptance"] is False,"STATE_SCOPE")
    need(tuple(x["arm"] for x in state["history"])==ARMS and all(x["metric_valid"] for x in state["history"]),"INCOMPLETE")
    rows=[review(a.root/x["arm"],x) for x in state["history"]]
    need(len({r["normalized_world_sha256"] for r in rows})==1,"WORLD_DRIFT")
    empty=[rows[i]["native_rtf"] for i in (1,2)];loaded=[rows[i]["native_rtf"] for i in (0,3)]
    delta=(sum(empty)-sum(loaded))*50
    drift=max(abs(empty[0]-empty[1]),abs(loaded[0]-loaded[1]))*100
    decision="PAYLOAD_COST_REPRODUCED" if delta>=3 and drift<=3 else "HOLD_DRIFT_OR_EFFECT"
    need(decision==state["comparison"]["decision"],"DECISION_REPLAY")
    print(json.dumps({"source_sha":PIN,"state_sha256":digest(a.root/"state.json"),"scope":"INDEPENDENT_STATIC_DIAGNOSTIC_NOT_FINAL_B_QA","arms":rows,"empty_minus_loaded_pp":delta,"drift_pp":drift,"decision":decision,"product_acceptance":False}))
if __name__=="__main__":main()
