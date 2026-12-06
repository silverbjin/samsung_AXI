"""Owner independent archive review. Strict B, raw, nominal shadow, manifest.
A failed evidence gate never grants release or motion authority.
"""
import argparse,json,tempfile
from pathlib import Path
def save(p,d):
    with p.open("x") as f:json.dump(d,f,indent=2,sort_keys=True,allow_nan=False);f.write("\n")
def run(a):
    a.out.mkdir(parents=True,exist_ok=False)
    result=dict(scope="OWNER_NOMINAL_ARCHIVE_REVIEW_ONLY",source_sha=a.source_sha,run_id=a.run_id,mode=a.mode,
        motion_authorization="NONE",owner_acceptance="REVIEW_REQUIRED",safety_equivalence="NOT_PROVEN",result="HOLD",stages={})
    stage="IMPORT"
    try:
        from smartdish_e_product_qa_adapter import intake,review
        from smartdish_e_arch_live_review import review as raw_review
        from smartdish_e_arch_safety_live_review import audit
        from smartdish_e_arch_owner_manifest import verify
        stage="INTAKE"
        with tempfile.TemporaryDirectory() as d:
            root,identity=intake(a.tar,a.sidecar,d);result["archive"]=identity;result["stages"][stage]="PASS"
            stage="MANIFEST";m=verify(root,a.repo,a.source_sha,a.run_id,a.mode);save(a.out/"owner_manifest_review.json",m);result["stages"][stage]="PASS"
            stage="B";b=review(root,a.repo,a.out,a.source_sha,a.run_id,owner=a.mode=="private",fixture=a.mode=="fixture",ai_off=a.mode=="off",owner_off=a.mode=="off")|{"archive":identity}
            save(a.out/"e_independent_qa.json",b);result["stages"][stage]="PASS"
            stage="RAW";raw=raw_review(root,a.source_sha,a.run_id)|identity;save(a.out/"arch_shadow_review.json",raw)
            if raw["result"]!="OBSERVATION_INTEGRITY_PASS":raise ValueError("OWNER_RAW_HOLD")
            result["stages"][stage]="PASS"
            stage="NATIVE_RAW"
            from smartdish_e_rtf04_owner_native import audit as native_audit
            nr=native_audit(root,a.repo,a.source_sha,a.run_id,a.mode)
            if nr is not None:save(a.out/"rtf04_native_archive_review.json",nr)
            result["stages"][stage]="PASS" if nr is not None else "NOT_REQUESTED"
            stage="RTF05_TF_EVIDENCE"
            from smartdish_e_rtf05_runtime import audit as tf_audit
            tr=tf_audit(root,a.source_sha,a.run_id,mode=a.mode)
            if tr is not None:save(a.out/"rtf05_tf_evidence_review.json",tr|identity)
            result["stages"][stage]="PASS" if tr is not None else "NOT_REQUESTED"
            stage="RTF06_TF_INGRESS"
            from smartdish_e_rtf06_product_ingress import audit as ingress_audit
            ir=ingress_audit(root,a.source_sha,a.run_id,owner=True)
            if ir is not None:save(a.out/"rtf06_tf_ingress_review.json",ir|identity)
            result["stages"][stage]="PASS" if ir is not None else "NOT_REQUESTED"
            stage="SHADOW";s=audit(root,a.source_sha,a.run_id,b,owner_mode=a.mode)|identity;save(a.out/"arch_safety_live_review.json",s)
            if s["result"]!="NOMINAL_SHADOW_COMPARISON_PASS":raise ValueError("OWNER_SHADOW_HOLD")
            result["stages"][stage]="PASS"
            stage="PERF_OWNER"
            from smartdish_e_perf_owner_admission import review_owner
            perf=review_owner(root,a.source_sha,a.run_id,a.mode)
            save(a.out/"owner_perf_review.json",perf);result["stages"][stage]="PASS"
            if a.mode=="off":
                stage="RTF80"
                from smartdish_e_rtf80_gate import review_archive
                metric=review_archive(root,a.source_sha,a.run_id)
                save(a.out/"rtf80_review.json",metric)
                if metric["result"]!="RTF80_METRIC_PASS":raise ValueError("OWNER_RTF80_HOLD")
                result["stages"][stage]="PASS"
                stage="MVP_OFF_FORMAL"
                from smartdish_mvp_off_acceptance_qa import formal,review_identity,optimization_review
                e=json.loads((root/"session/evidence.json").read_text())
                if formal(e):
                    r=review_identity(root,a.repo,e,a.source_sha,a.run_id)
                    o=optimization_review(root,a.repo,e,r,metric,archive=a.tar,sidecar=a.sidecar,bqa=b)
                    save(a.out/"mvp_off_formal_review.json",o)
                    # No skipped native/TF/raw or shadow stage in the formal profile.
                    if not all(result["stages"].get(k)=="PASS" for k in ("B","RAW","NATIVE_RAW","RTF05_TF_EVIDENCE","RTF06_TF_INGRESS","SHADOW","PERF_OWNER","RTF80")):
                        raise ValueError("MVP_OFF_FORMAL_REQUIRED_STAGE")
                    result["stages"][stage]="PASS"
                else:result["stages"][stage]="NOT_REQUESTED"
        result["result"]="OWNER_NOMINAL_ARCHIVE_QA_PASS_REVIEW_REQUIRED"
    except Exception as exc:
        result["stages"][stage]="FAIL";result["first_error"]=type(exc).__name__+":"+str(exc)
    save(a.out/"owner_review.json",result);print(json.dumps(result,allow_nan=False))
    return 0 if result["result"]=="OWNER_NOMINAL_ARCHIVE_QA_PASS_REVIEW_REQUIRED" else 3
def main():
    p=argparse.ArgumentParser()
    for k in ("tar","sidecar","repo","out"):p.add_argument("--"+k,type=Path,required=True)
    for k in ("source-sha","run-id"):p.add_argument("--"+k,required=True)
    p.add_argument("--mode",choices=("off","fixture","private"),required=True)
    return run(p.parse_args())
if __name__=="__main__":raise SystemExit(main())
