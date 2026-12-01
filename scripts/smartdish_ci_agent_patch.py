"""Trusted small-patch admission. Does not execute agent-generated code.
Each run yields a candidate only; no main/integration update or safety approval.
"""
import argparse, ast, hashlib, json, re, subprocess
from pathlib import Path
ACTUAL = {
 "scripts/smartdish_e_ci_apt.sh", "scripts/smartdish_e_ci_apt_policy.sh",
 "scripts/smartdish_e_product_ui_ci.py", "tests/smartdish_e_product_off_dds.py",
 "tests/test_smartdish_e_ci_apt_policy.sh",
}
PROBE = {"tests/fixtures/smartdish_ci_agent_probe.py"}
MODES = {"probe":PROBE,"actual":ACTUAL,"perf_profile":{"scripts/smartdish_e_perf_profile.py"},"perf_diagnose":set()}
FIELDS = {"status","first_fault","hypothesis","evidence","impact","verification","patch"}
def need(ok, code):
    if not ok: raise ValueError(code)
def git(root,*args):
    return subprocess.check_output(["git","-C",str(root),*args],text=True,timeout=20)
def digest(b):return hashlib.sha256(b).hexdigest()
def prepare(root,response,mode,source):
    need(set(response)==FIELDS and all(type(x) is str for x in response.values()),"AGENT_SCHEMA")
    need(mode in MODES and re.fullmatch("[0-9a-f]{40}",source),"AGENT_SCOPE")
    need(git(root,"rev-parse","HEAD").strip()==source,"AGENT_SOURCE")
    need(not git(root,"status","--porcelain","--untracked-files=no").strip(),"AGENT_DIRTY_TREE")
    need(all(response[k].strip() for k in FIELDS-{"patch","status"}),"AGENT_EMPTY_REASON")
    need(response["status"] in ("PATCH","HOLD"),"AGENT_STATUS")
    patch=response["patch"];allowed=MODES[mode]
    if response["status"]=="HOLD":
        need(not patch.strip(),"AGENT_HOLD_WITH_PATCH")
        return {"status":"HOLD","source_sha":source,"files":[]}
    need(0<len(patch.encode())<=30000 and patch.endswith("\n"),"AGENT_PATCH_SIZE")
    need("\x00" not in patch and "\r" not in patch,"AGENT_PATCH_CONTROL")
    headers=re.findall(r"^diff --git a/([^\n ]+) b/([^\n ]+)$",patch,re.M)
    need(headers and len(headers)<=3 and len(set(headers))==len(headers),"AGENT_PATCH_FILES")
    need(all(a==b and a in allowed for a,b in headers),"AGENT_PATH_DENIED")
    need(not re.search(r"^(?:new file mode|deleted file mode|old mode|new mode|rename |copy |GIT binary patch|Binary files )",patch,re.M),"AGENT_PATCH_METADATA")
    subprocess.run(["git","-C",str(root),"apply","--check","--index","-"],input=patch,text=True,check=True,timeout=20)
    subprocess.run(["git","-C",str(root),"apply","--index","-"],input=patch,text=True,check=True,timeout=20)
    changes=git(root,"diff","--cached","--name-status").splitlines()
    paths={a for a,b in headers}
    need(set(changes)=={"M\t"+p for p in paths},"AGENT_DIFF_DRIFT")
    need(not git(root,"diff","--cached","--check").strip(),"AGENT_WHITESPACE")
    for p in paths:
        path=root/p
        need(path.is_file() and not path.is_symlink(),"AGENT_FILE_TYPE")
        if path.suffix==".py":ast.parse(path.read_text(),filename=p)
        elif path.suffix==".sh":subprocess.run(["bash","-n",str(path)],check=True,timeout=10)
    if mode=="probe":
        # Never import/execute arbitrary generated code. A one-expression fixture
        # has an exact known repair and is not product acceptance.
        actual=ast.parse((root/next(iter(PROBE))).read_text())
        expected=ast.parse("def add(a,b):\n    return a+b\n")
        need(ast.dump(actual)==ast.dump(expected),"AGENT_PROBE_EXPECTED_AST")
    return {"status":"PROBE_PATCH_PASS" if mode=="probe" else "STATIC_CANDIDATE_ONLY","source_sha":source,"files":sorted(paths),"patch_sha256":digest(patch.encode())}
def main():
    p=argparse.ArgumentParser()
    for k in ("root","response","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--mode",choices=tuple(MODES),required=True);p.add_argument("--source-sha",required=True)
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    raw=a.response.read_bytes();need(len(raw)<=60000,"AGENT_RESPONSE_SIZE")
    response=json.loads(raw);receipt=prepare(a.root,response,a.mode,a.source_sha)
    (a.out/"result.json").write_text(json.dumps(receipt,indent=2)+"\n")
    (a.out/"response.json").write_bytes(raw)
    if response["status"]=="PATCH":(a.out/"candidate.patch").write_text(response["patch"])
    print(receipt["status"])
if __name__=="__main__":main()
