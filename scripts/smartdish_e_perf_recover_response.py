"""One-time, hash-bound recovery of actual Copilot response; no new inference."""
import argparse,hashlib,json,re
from pathlib import Path
from smartdish_ci_agent_patch import FIELDS,strict_profile_patch
RAW="2712c8869da1e3884bd3427c962275da878d58f25f6cf1f04fbc8e66096c0823"
PATCH="a3b044861daad3d6294ca9cf633661233d2c622262eb24c16eabf3aca35094e0"
SOURCE="b1309b6dcaac5905169a4b00a01059468a660129"
def need(ok,reason):
    if not ok:raise ValueError(reason)
def recover(raw,schema):
    need(hashlib.sha256(raw).hexdigest()==RAW,"RECOVERY_RAW_HASH")
    text=raw.decode("utf-8");start=text.index("{")
    data=json.loads(text[start:]);need(set(data)==set(schema)|FIELDS,"RECOVERY_KEYS")
    need(all(data[k]==v for k,v in schema.items()),"RECOVERY_SCHEMA_ECHO")
    result={k:data[k] for k in sorted(FIELDS)}
    need(result["status"]=="PATCH","RECOVERY_STATUS")
    p=result["patch"];need(p.count("@@ -1,3 +1,34 @@")==1,"RECOVERY_HUNK")
    result["patch"]=p.replace("@@ -1,3 +1,34 @@","@@ -1,3 +1,45 @@",1)
    need(hashlib.sha256(result["patch"].encode()).hexdigest()==PATCH,"RECOVERY_PATCH_HASH")
    strict_profile_patch(result["patch"])
    return result
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--raw",type=Path,required=True);p.add_argument("--schema",type=Path,required=True);p.add_argument("--out",type=Path,required=True)
    a=p.parse_args();r=recover(a.raw.read_bytes(),json.loads(a.schema.read_text()))
    a.out.write_text(json.dumps(r,ensure_ascii=False)+"\n")
    print("PERF_COPILOT_ORIGINAL_RESPONSE_RECOVERED_NO_NEW_CALL")
if __name__=="__main__":main()
