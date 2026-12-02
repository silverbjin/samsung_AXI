"""Read-only RED/GREEN replay of the exact prior CI artifacts; no ROS, no new mission."""
import argparse,hashlib,importlib.util,json,tempfile
from pathlib import Path
from smartdish_a04_ecm import verify_ticks
from smartdish_a04_motion import contact_category
from smartdish_e_product_qa_adapter import intake
import smartdish_b_product_evidence_qa as b

SOURCE="d2ec6f8b89f7bc423724bec13de9b3aa6a536cea"
PINS={
    "red":("46348091290","3","b1034997781e92c9e376d5d039a9ffa1c26da4ab67f7169e63579b130c126ab6",120),
    "green":("46348091315",None,"1eddc303526b9e420effcca8473fa1b589fe64874bab45fdf559eb741d5d80d7",119),
}
MISSING=[76221000000,76627000000,77025000000,78057000000,78719000000,79083000000,79274000000]
def require(v,msg):
    if not v:raise RuntimeError(msg)
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--baseline",type=Path,required=True)
    p.add_argument("--red",type=Path,required=True);p.add_argument("--green",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=True)
    spec=importlib.util.spec_from_file_location("immutable_old_ecm",a.baseline)
    old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
    for label in ("red","green"):
        run,slot,digest,count=PINS[label]
        src=getattr(a,label);tar=src/"a04-live.tar.gz"
        require(b.sha(tar)==digest,"E_SUPPORT_PINNED_TAR")
        with tempfile.TemporaryDirectory() as tmp:
            root,manifest=intake(tar,src/"a04-live.tar.gz.sha256",tmp)
            require(manifest==dict(tar_sha256=digest,internal_files=count),"E_SUPPORT_INDEX")
            p=root/"session";e=b.js(p/"evidence.json")
            require(e["source_sha"]==SOURCE and str(e["run_id"])==run and
                    (root/"source_sha.txt").read_text().strip()==SOURCE and e.get("cold_slot")==slot,"E_SUPPORT_ID")
            args=(p/"ecm_ticks.tsv",p/"ecm_pairs.tsv",e["moving"]["legs"],b.js(p/"static/geometry.json"),contact_category,"product")
            baseline=old.verify_ticks(*args);current=verify_ticks(*args)
            require(baseline==e["moving"]["ecm_review"],"E_SUPPORT_ORIGINAL_A_RECEIPT")
            # Independent original B implementation remains unchanged.
            _,rc,floor,obs=b.geometry(p/"static",p)
            try:
                b.replay(p,e,rc,floor,obs,a.out,label)
                b_verdict="PASS"
            except b.QAError as exc:
                b_verdict=str(exc)
            record=dict(scope="OFFLINE_VALIDATOR_REGRESSION_NOT_NEW_PHYSICAL_RUN",source_sha=SOURCE,run_id=run,cold_slot=slot,
                        archive=manifest,old_a=baseline,new_a=current,independent_b=b_verdict)
            b.save(a.out/(label+".json"),record)
            require(baseline["pass"],"E_SUPPORT_EXPECT_OLD_A_PASS")
            if label=="red":
                r=current["phases"][1];s=r["support_evidence"]["tray"]
                require(not current["pass"] and r["errors"]==["TRAY_SUPPORT_STEP_UNPROVEN"] and
                        r["samples"]==67262 and r["positive_tray_steps"]==67255 and
                        s["missing_steps"]==7 and s["max_consecutive_missing_steps"]==1 and
                        s["missing_sample_sim_ns"]==MISSING and b_verdict=="POSITIVE_SUPPORT",
                        "E_SUPPORT_RED_NOT_REPRODUCED")
            else:
                require(current["pass"] and b_verdict=="PASS","E_SUPPORT_GREEN_REGRESSION")
    print("E_PRODUCT_SUPPORT_CONTRACT_RED_GREEN_PASS_NOT_PHYSICAL_REQUALIFICATION")
if __name__=="__main__":main()
