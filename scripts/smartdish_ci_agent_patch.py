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
MODES = {"probe":PROBE,"actual":ACTUAL,"perf_profile":{"scripts/smartdish_e_perf_profile.py"},"perf_manifest":{"scripts/smartdish_e_perf_runtime_manifest.py"},"perf_diagnose":set()}
FIELDS = {"status","first_fault","hypothesis","evidence","impact","verification","patch"}
def need(ok, code):
    if not ok: raise ValueError(code)
def git(root,*args):
    return subprocess.check_output(["git","-C",str(root),*args],text=True,timeout=20)
def digest(b):return hashlib.sha256(b).hexdigest()
def strict_profile_patch(patch,mode="perf_profile"):
    """One existing pure module; every diff body line must be accounted for."""
    p=next(iter(MODES[mode]))
    lines=patch.splitlines()
    need(lines[:3]==["diff --git a/"+p+" b/"+p,"--- a/"+p,"+++ b/"+p],"PERF_PATCH_HEADER")
    need(len(lines)>4,"PERF_PATCH_EMPTY")
    i=3
    while i<len(lines):
        m=re.fullmatch(r"@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@(?: .*)?",lines[i])
        need(m is not None,"PERF_PATCH_HUNK")
        old=int(m.group(2) or 1);new=int(m.group(4) or 1);i+=1
        a=b=0
        while i<len(lines) and not lines[i].startswith("@@ "):
            line=lines[i]
            need(bool(line) and line[0] in " +-","PERF_PATCH_BODY")
            a+=line[0] in " -";b+=line[0] in " +";i+=1
        need((a,b)==(old,new),"PERF_PATCH_HUNK_COUNT")
def pure_profile(path):
    tree=ast.parse(path.read_text())
    fn=[x for x in tree.body if isinstance(x,ast.FunctionDef)]
    need(len(fn)==1 and fn[0].name=="resolve" and not fn[0].decorator_list,"PERF_PURE_FUNCTION")
    allowed_imports={"json","hashlib","re"}
    for x in tree.body:
        if isinstance(x,ast.Import):
            need(all(a.name in allowed_imports and a.asname is None for a in x.names),"PERF_PURE_IMPORT")
        else:need(isinstance(x,ast.FunctionDef) or (isinstance(x,ast.Expr) and isinstance(x.value,ast.Constant) and isinstance(x.value.value,str)),"PERF_PURE_TOPLEVEL")
    allowed_nodes=(ast.Module,ast.Expr,ast.Constant,ast.Import,ast.alias,ast.FunctionDef,ast.arguments,ast.arg,
        ast.If,ast.Assign,ast.Return,ast.Raise,ast.BoolOp,ast.And,ast.Or,ast.UnaryOp,ast.Not,ast.Compare,
        ast.Is,ast.IsNot,ast.Eq,ast.NotEq,ast.In,ast.NotIn,ast.Name,ast.Load,ast.Store,ast.Tuple,ast.List,
        ast.Set,ast.Dict,ast.Call,ast.keyword,ast.Attribute,ast.Subscript,ast.IfExp)
    for x in ast.walk(tree):
        need(isinstance(x,allowed_nodes),"PERF_PURE_AST:"+type(x).__name__)
        if isinstance(x,ast.Name):need(not x.id.startswith("_"),"PERF_PURE_NAME")
        if isinstance(x,ast.Attribute):need(x.attr in ("dumps","fullmatch","sha256","encode","hexdigest") and isinstance(x.ctx,ast.Load),"PERF_PURE_ATTR")
        if isinstance(x,ast.Call):
            if isinstance(x.func,ast.Name):need(x.func.id in ("isinstance","type","ValueError","str"),"PERF_PURE_CALL")
            else:need(isinstance(x.func,ast.Attribute),"PERF_PURE_CALL")
    args=fn[0].args
    need([a.arg for a in args.args]==["profile","ai_mode","source_sha","run_id"] and not args.posonlyargs and not args.kwonlyargs and args.vararg is None and args.kwarg is None and not args.defaults,"PERF_PURE_SIGNATURE")
def pure_manifest(path):
    """Narrow pure function, no I/O, no dynamic code, no execution in writer job."""
    tree=ast.parse(path.read_text())
    funcs=[x for x in tree.body if isinstance(x,ast.FunctionDef)]
    need(len(funcs)==1 and funcs[0].name=="build" and not funcs[0].decorator_list,"PERF_MANIFEST_FUNCTION")
    fn=funcs[0];args=fn.args
    need([a.arg for a in args.args]==["profile","ai_mode","source_sha","run_id","runtime_hashes"] and not args.posonlyargs and not args.kwonlyargs and args.vararg is None and args.kwarg is None and not args.defaults and fn.returns is None and all(a.annotation is None for a in args.args),"PERF_MANIFEST_SIGNATURE")
    for x in tree.body:
        if isinstance(x,ast.Import):
            need(all(a.name in ("json","hashlib","re") and a.asname is None for a in x.names),"PERF_MANIFEST_IMPORT")
        elif isinstance(x,ast.ImportFrom):
            need(x.level==0 and x.module=="smartdish_e_perf_profile" and len(x.names)==1 and x.names[0].name=="resolve" and x.names[0].asname is None,"PERF_MANIFEST_IMPORT")
        else:need(x is fn or (isinstance(x,ast.Expr) and isinstance(x.value,ast.Constant) and isinstance(x.value.value,str)),"PERF_MANIFEST_TOPLEVEL")
    nodes=(ast.Module,ast.Expr,ast.Constant,ast.Import,ast.ImportFrom,ast.alias,ast.FunctionDef,ast.arguments,ast.arg,ast.If,ast.Assign,ast.Return,ast.Raise,ast.BoolOp,ast.And,ast.Or,ast.UnaryOp,ast.Not,ast.Compare,ast.Is,ast.IsNot,ast.Eq,ast.NotEq,ast.In,ast.NotIn,ast.Name,ast.Load,ast.Store,ast.Tuple,ast.List,ast.Set,ast.Dict,ast.Call,ast.keyword,ast.Attribute,ast.Subscript,ast.IfExp,ast.GeneratorExp,ast.comprehension)
    for x in ast.walk(tree):
        need(isinstance(x,nodes),"PERF_MANIFEST_AST:"+type(x).__name__)
        if isinstance(x,ast.Name):
            need(not x.id.startswith("_"),"PERF_MANIFEST_NAME")
            if isinstance(x.ctx,ast.Store):need(x.id not in ("resolve","json","hashlib","re","build","profile","ai_mode","source_sha","run_id","runtime_hashes"),"PERF_MANIFEST_REBIND")
        if isinstance(x,ast.Attribute):need(x.attr in ("dumps","fullmatch","sha256","encode","hexdigest","values") and isinstance(x.ctx,ast.Load),"PERF_MANIFEST_ATTR")
        if isinstance(x,ast.Call):
            if isinstance(x.func,ast.Name):need(x.func.id in ("resolve","isinstance","type","ValueError","str","dict","set","all"),"PERF_MANIFEST_CALL")
            else:need(isinstance(x.func,ast.Attribute),"PERF_MANIFEST_CALL")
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
    if mode in ("perf_profile","perf_manifest"):strict_profile_patch(patch,mode)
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
    if mode=="perf_profile":pure_profile(root/next(iter(MODES[mode])))
    if mode=="perf_manifest":pure_manifest(root/next(iter(MODES[mode])))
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
