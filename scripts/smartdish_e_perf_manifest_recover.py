"""Single historical Copilot response recovery, immutable bytes; no inference."""
import argparse
import hashlib
import json
import zipfile
from pathlib import Path
from smartdish_ci_agent_patch import FIELDS, strict_profile_patch

ZIP="c3a9dbba5c00c5dac37fd2486cdc87179f07eeef05ef24e30994ef913abc1664"
RAW="42929409a12690b1dbb083314acbecd2ec7417252453e7b4461e8063161bc33f"
PATCH="df63d13a77e63a65149b3234179b33a5a2c6814c5386efe1b0af7aa5b18a7fb3"
def need(ok,code):
    if not ok:raise ValueError(code)
def recover(path):
    need(hashlib.sha256(path.read_bytes()).hexdigest()==ZIP,"MANIFEST_RECOVERY_ZIP")
    with zipfile.ZipFile(path) as z:
        need(sorted(z.namelist())==["cli.stderr","exit.txt","response.raw"] and z.testzip() is None,"MANIFEST_RECOVERY_MEMBERS")
        need(z.read("exit.txt")==b"0\n" and z.read("cli.stderr")==b"","MANIFEST_RECOVERY_EXIT")
        raw=z.read("response.raw")
    need(hashlib.sha256(raw).hexdigest()==RAW,"MANIFEST_RECOVERY_RAW")
    prefix,data=raw.decode("utf-8").split("\n\n",1)
    need(prefix=="I’m tracing the trusted failure against the manifest contract and existing binding/profile code before deciding PATCH or HOLD.","MANIFEST_RECOVERY_PREFIX")
    r=json.loads(data);need(set(r)==FIELDS and all(type(x) is str for x in r.values()) and r["status"]=="PATCH","MANIFEST_RECOVERY_SCHEMA")
    p=r["patch"];need(p.count("@@ -1,3 +1,16 @@")==1,"MANIFEST_RECOVERY_HUNK")
    r["patch"]=p.replace("@@ -1,3 +1,16 @@","@@ -1,3 +1,19 @@",1)
    need(hashlib.sha256(r["patch"].encode()).hexdigest()==PATCH,"MANIFEST_RECOVERY_PATCH")
    strict_profile_patch(r["patch"],"perf_manifest")
    return r
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--zip",type=Path,required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    a.out.write_text(json.dumps(recover(a.zip),ensure_ascii=False)+"\n")
    print("PERF05_MANIFEST_ORIGINAL_RESPONSE_RECOVERED_NO_NEW_CALL")
