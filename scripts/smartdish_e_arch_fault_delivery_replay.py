"""Replay original actual RED: the sampled fault was absent from old heartbeats.
Simulate only new delivery scheduling on that immutable history; no live claim.
"""
import argparse,gzip,json,tempfile
from pathlib import Path
from smartdish_e_arch_fault_latch import FaultLatch,heartbeat_due
def main():
    from smartdish_e_product_qa_adapter import intake
    p=argparse.ArgumentParser()
    for k in ("tar","sidecar","out"):p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args()
    with tempfile.TemporaryDirectory() as d:
        root,receipt=intake(a.tar,a.sidecar,d);base=root/"session/architecture_shadow"
        assert receipt["tar_sha256"]=="39f0d2fa2cfc6ea8112d52e690f288990f0cd6089255ab404a2355bfe5dac302"
        hb=[json.loads(x)["row"] for x in (base/"health_received.jsonl").open()]
        original={x["health_seq"]:x for x in hb};latch=FaultLatch();last=0.;last_id=None;beats=[];miss=[];newseq=[]
        with gzip.open(base/"safety/history.jsonl.gz","rt") as f:
            for l in f:
                r=json.loads(l);ident=r["identity"];now=r["steady_s"];new=latch.observe(r)
                if new:
                    newseq.append(r["health_seq"])
                    if r["health_seq"] not in original or not original[r["health_seq"]]["candidate_faults"]:miss.append(r["health_seq"])
                if heartbeat_due(now,last,ident,last_id,new):
                    if new or latch.codes:beats.append(dict(health_seq=r["health_seq"],steady_s=now,instant=r["candidate_faults"],effective=latch.heartbeat_faults(r["candidate_faults"]),immediate=new))
                    last=now;last_id=ident
        assert len(miss)==len(newseq)==1 and beats and beats[0]["health_seq"]==miss[0] and beats[0]["immediate"] and all("ODOM_FRESHNESS" in x["effective"] for x in beats)
        result=receipt|dict(scope="ACTUAL_RED_HISTORY_SCHEDULING_REPLAY_NOT_NEW_LIVE_DELIVERY",original_heartbeat_missed_fault_seqs=miss,
            first_latched=latch.first,new_fault_beat=beats[0],subsequent_latched_beats=len(beats)-1,
            result="HISTORICAL_TRANSIENT_FAULT_DELIVERY_FIX_REPLAY_PASS",motion_authorization="NONE")
        a.out.write_text(json.dumps(result,indent=2)+"\n");print(json.dumps(result))
if __name__=="__main__":main()
