"""Check actual isolated Scan input receipt, provenance and unchanged safety profile."""
import argparse,json
from pathlib import Path
from tempfile import TemporaryDirectory
from smartdish_e_product_qa_adapter import intake
def main(a):
    with TemporaryDirectory() as d:
        root,archive=intake(a.tar,a.sidecar,d);p=root/"session"
        r=json.loads((p/"scan_ingress_receipt.json").read_text());e=json.loads((p/"evidence.json").read_text())
        assert r["source_sha"]==a.source_sha and r["run_id"]==a.run_id and r["motion_authorization"]=="NONE"
        assert r["thread_joined"] is True and r["error"] is None and r["unique"]>=3 and r["received"]==r["unique"]+r["invalid"]+r["duplicates"]
        assert e["scan_ingress"]==r
        out=dict(result="PERF06_ACTUAL_SCAN_INGRESS_PASS",source_sha=a.source_sha,run_id=a.run_id,receipt=r,archive=archive,motion_authorization="NONE")
        a.out.write_text(json.dumps(out,indent=2)+"\n")
if __name__=="__main__":
    p=argparse.ArgumentParser()
    for k in ("tar","sidecar","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--source-sha",required=True);p.add_argument("--run-id",required=True);main(p.parse_args())
