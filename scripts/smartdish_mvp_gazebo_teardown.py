"""Owner 2026-12-05: Gazebo teardown faults are diagnostic, not MVP gates."""
import re
POLICY="OWNER_20261205_GAZEBO_TEARDOWN_DIAGNOSTIC_ONLY"
def evaluate(e):
    a=e["launch_child_review"];q=e.get("quiescence",{});w=e.get("launch_writer_shutdown",{})
    base=(q.get("paused") is True and q.get("clock_quiescent") is True
          and w.get("all_writers_exited") is True and w.get("remaining")==[]
          and e.get("cleanup")=={"exit":0,"forced":False}
          and len(e.get("lifecycle_shutdown",{}))==3
          and set(e["lifecycle_shutdown"].values())=={"ACK"}
          and e.get("moving",{}).get("nav_quiescent") is True)
    waived=[];blocking=[]
    for fault in a["faults"]:
        m=re.fullmatch(r"CRASH_OR_KILL:\[(gazebo-\d+)\] (?:Segmentation fault|Aborted \(core dumped\)).*",fault)
        if not m:m=re.fullmatch(r"UNEXPECTED_EXIT:(gazebo-\d+):(?:-?\d+)",fault)
        row=a["children"].get(m.group(1),{}) if m else {}
        if (base and m and "SIGINT" in row.get("signals",[])
            and not any(s in row.get("signals",[]) for s in ("SIGKILL","SIGTERM"))
            and row.get("exit") not in (-9,None)):
            waived.append(fault)
        else:blocking.append(fault)
    ok=base and not blocking and (a["pass"] is True or bool(waived))
    return dict(policy=POLICY,pass_gate=ok,raw_launch_pass=a["pass"],waived=waived,blocking=blocking,cleanup_proven=base,scope="MVP_ONLY_NOT_PRODUCT_ACCEPTANCE")
def gate(e,enabled=False):
    if not enabled:return e["launch_child_review"]["pass"]
    r=evaluate(e);e["mvp_gazebo_teardown_gate"]=r
    return r["pass_gate"]
