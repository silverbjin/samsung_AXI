"""Trusted exact preimage wiring: never imports or executes generated candidate."""
import argparse
import ast
import hashlib
from pathlib import Path
FILES = {
    "scripts/smartdish_a04_no_goal.py": (
        "eee6540210e169445544031a72492089107b39b3",
        '        evidence["launch_argv"]=cmd\n        proc=subprocess.Popen',
        '        evidence["launch_argv"]=cmd\n        if product_session is not None:\n            from smartdish_e_perf_runtime_binding import attach\n            attach(evidence,os.environ.get("SMARTDISH_E_PERF_PROFILE"),ai_off)\n        proc=subprocess.Popen'),
    "scripts/smartdish_e_product_qa_adapter.py": (
        "e395e3431a62b24f43dd42a1d277a66de023e69e",
        '    e=js(p/"evidence.json");b.require_session(e,source,run);audit_mode(e,ai_off,owner_off=owner_off)\n',
        '    e=js(p/"evidence.json");b.require_session(e,source,run);audit_mode(e,ai_off,owner_off=owner_off)\n    from smartdish_e_perf_runtime_binding import verify_archive\n    verify_archive(e,repo,source,run,ai_off)\n'),
}
def gitblob(raw):
    return hashlib.sha1(("blob %d\0"%len(raw)).encode()+raw).hexdigest()
def wire(root):
    changes={}
    for name,(blob,old,new) in FILES.items():
        p=root/name;raw=p.read_bytes()
        if gitblob(raw)!=blob or raw.decode().count(old)!=1:
            raise ValueError("PERF_RUNTIME_WIRE_PREIMAGE:"+name)
        data=raw.decode().replace(old,new)
        ast.parse(data,filename=name);changes[p]=data.encode()
    for p,data in changes.items():p.write_bytes(data)
def check(root):
    for name,(blob,old,new) in FILES.items():
        text=(root/name).read_text()
        if text.count(new)!=1 or gitblob(text.replace(new,old).encode())!=blob:
            raise ValueError("PERF_RUNTIME_WIRE_DRIFT:"+name)
        ast.parse(text,filename=name)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--root",type=Path,default=Path("."));p.add_argument("--check",action="store_true");a=p.parse_args()
    if a.check:check(a.root)
    else:wire(a.root);check(a.root)
