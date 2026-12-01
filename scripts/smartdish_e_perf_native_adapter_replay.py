#!/usr/bin/env python3
"""Full archive test of the exact candidate adapter; typed Clock unchanged."""
import argparse,json,hashlib
from pathlib import Path
from smartdish_e_arch_contact_projection import Projection,sha,need
from smartdish_e_perf_native_projection_bench import python_project
from smartdish_e_perf_native_projection_full_replay import replay,negatives
def main():
    p=argparse.ArgumentParser()
    for name in ("archive","archive-sha","source-sha","run-id","library","out"):p.add_argument("--"+name,required=True)
    a=p.parse_args();lib=Path(a.library);digest=sha(lib)
    def wrapper(projection):
        def project(kind,raw):
            if kind==0:return python_project(kind,raw)
            m=projection.decode(raw);s=m.header.stamp
            return s.sec,s.nanosec,tuple((h.collision1.name,h.collision2.name) for h in m.contacts)
        return project
    test=Projection(lib,digest);cases=negatives(wrapper(test))
    adapter=Projection(lib,digest)
    data=replay(Path(a.archive),a.archive_sha,a.source_sha,a.run_id,wrapper(adapter))
    receipt=adapter.receipt(a.source_sha,a.run_id,data["final_state"]["contact"]["counts"])
    need(receipt["complete"],"CANDIDATE_RECEIPT")
    result=dict(scope="FULL_EXACT_CANDIDATE_CONTACT_ADAPTER_REPLAY_NOT_PRODUCT",source_sha=a.source_sha,run_id=a.run_id,
                archive_sha256=a.archive_sha,library_sha256=digest,negative_cases=cases,replay=data,receipt=receipt,
                clock_path="EXISTING_TYPED",motion_authorization="NONE",acceptance=False)
    with Path(a.out).open("x") as f:json.dump(result,f,indent=2,allow_nan=False)
    print(json.dumps(result,separators=(",",":")))
if __name__=="__main__":main()
