"""Reproduce actual initial TF-missing RED without inventing recovery."""
import argparse,gzip,json,tempfile
from pathlib import Path
from smartdish_e_arch_preaccept import PreparedGate,prepared_receipt,initial_tf_pending
from smartdish_e_arch_preaccept_channel import RequestObservation
def audit(root):
    p=Path(root)/"session";a=p/"architecture_shadow";geom=json.loads((p/"static/geometry.json").read_text())
    child=json.loads((a/"safety/preaccept_events.json").read_text())
    ev=child["events"][-1];assert ev["event"]["kind"]=="prepare"
    assert ev["event"]["request"]["leg"]=="TO_HOME"
    with gzip.open(a/"safety/history.jsonl.gz","rt") as f:
        row=next(x for x in map(json.loads,f) if x["health_seq"]==6830)
    orig=row["preaccept_receipt"];r=prepared_receipt(orig["request"]|{"loaded_ids":orig["loaded_ids"]},row,geom)
    assert r["faults"]==orig["instant_faults"] and initial_tf_pending(row,r)
    c=RequestObservation(orig["request"]["source_sha"],orig["request"]["run_id"],geom,lambda _:None)
    # Prior legs are already closed; replay just the original final request.
    c.seq=ev["event"]["seq"]-1
    assert c.receive(ev["event"],ev["received_ns"])
    new=c.sample(row);assert new["readiness_pending"]==orig["instant_faults"] and new["faults"]==[]
    g=PreparedGate(c.source,c.run);assert g.prepare(orig["request"]|{"loaded_ids":orig["loaded_ids"]},ev["event"]["steady_ns"])
    q=next(x for x in map(json.loads,(a/"prepare_received.jsonl").open()) if x["row"]["health_seq"]==6830)
    assert not g.observe(new,q["received_ns"],q["received_ns"]) and g.fault is None
    assert not g.decision(q["received_ns"])["ready_shadow"]
    assert len(json.loads((a/"preaccept_parent.json").read_text())["dispatches"])==2
    return dict(result="ORIGINAL_INITIAL_TF_RED_REPLAY_NO_SEND_PASS",original_actual_mission="FAIL",source_health_seq=6830,original_faults=orig["faults"],candidate=new,ready_shadow=False,recovery="NOT_OBSERVED_ORIGINAL_ENDED",scope="REPLAY_ONLY")
def main():
    from smartdish_e_product_qa_adapter import intake
    p=argparse.ArgumentParser()
    for k in ("tar","sidecar","out"):p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args()
    with tempfile.TemporaryDirectory() as d:
        root,meta=intake(a.tar,a.sidecar,d);assert meta["tar_sha256"]=="1d1fb8e84ac11867507d459b99633c2b986946956286ef0fe66afd0356b6eb7e"
        r=audit(root)|meta
    a.out.write_text(json.dumps(r,indent=2)+"\n");print(json.dumps(r))
if __name__=="__main__":main()
