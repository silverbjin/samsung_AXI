"""Original physical RED replay: request-to-UUID registration continuity only."""
import argparse,gzip,json,tempfile
from pathlib import Path
from smartdish_e_arch_registration_shadow import RegistrationWindow
from smartdish_e_arch_identity_channel import identity
def audit(root):
    p=Path(root)/"session";a=p/"architecture_shadow";parent=json.loads((a/"preaccept_parent.json").read_text())
    nav=[json.loads(x) for x in (p/"raw_stop/nav_events.jsonl").open()]
    inbox=json.loads((a/"safety/identity_events.json").read_text())
    ev=next(x for x in inbox["rows"] if x["event"]["kind"]=="accepted" and x["event"]["leg"]=="TO_HOME")
    d=next(x for x in parent["dispatches"] if x["request"]["leg"]=="TO_HOME")
    rows={}
    with gzip.open(a/"safety/history.jsonl.gz","rt") as f:
        for line in f:
            x=json.loads(line)
            if x["health_seq"] in (6277,6279,6280):rows[x["health_seq"]]=x
    origin=rows[6277];fault=rows[6279];next_row=rows[6280];i=identity(ev["event"])
    assert d["selected"]==origin["preaccept_receipt"] and fault["registration_candidate"]["reason"]=="ARCH_REGISTRATION_NO_ORIGINAL_PAIR"
    assert any(x["goal_uuid"]==i["goal_uuid"] and x["terminal_status"]=="CANCELED" for x in nav if x["kind"]=="terminal")
    old=RegistrationWindow(i);assert old.observe(i,fault["pose_tf"],fault["steady_s"])==fault["registration_candidate"]
    new=RegistrationWindow(i);assert new.seed_prepared(ev["event"],d["selected"],origin,ev["received_ns"])
    first=new.observe(i,fault["pose_tf"],fault["steady_s"]);second=new.observe(i,next_row["pose_tf"],next_row["steady_s"])
    assert first["status"]=="RECENT_ORIGINAL_TF_PENDING" and first["pair_stamp_ns"]==origin["pose_tf"]["latest"]["waffle_pi"]["sim_ns"]
    assert first["pair_received_s"]==origin["pose_tf"]["latest"]["waffle_pi"]["steady_s"] and second["status"]=="EXACT_CURRENT"
    return dict(result="ORIGINAL_RED_REGISTRATION_HANDOFF_REPLAY_PASS",original_actual_mission="FAIL",old=fault["registration_candidate"],candidate=first,recovery=second,source_health_seq=6277,actual_failure_seq=6279,scope="OFFLINE_REPLAY_NOT_LIVE_GREEN",motion_authorization="NONE")
def main():
    from smartdish_e_product_qa_adapter import intake
    p=argparse.ArgumentParser()
    for k in ("tar","sidecar","out"):p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args()
    with tempfile.TemporaryDirectory() as d:
        root,meta=intake(a.tar,a.sidecar,d)
        assert meta["tar_sha256"]=="2b6ac9893ef2cb4940e3783fe8382a79eb936755a92a8d7ac968ab83918adf92"
        r=audit(root)|meta
    a.out.write_text(json.dumps(r,indent=2)+"\n");print(json.dumps(r))
if __name__=="__main__":main()
