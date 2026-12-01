"""Allow one pure function consisting of one return expression, no calls or I/O."""
import ast,json,sys,hashlib
from pathlib import Path
PARAMS=["graph_ok","scan_age_s","odom_age_s","scan_limit_s","odom_limit_s"]
def validate(code):
    if len(code.encode())>4000:raise ValueError("CODE_LIMIT")
    t=ast.parse(code)
    if len(t.body)!=1 or not isinstance(t.body[0],ast.FunctionDef):raise ValueError("FUNCTION_ONLY")
    f=t.body[0];a=f.args
    if f.name!="classify" or f.decorator_list or f.returns is not None or a.posonlyargs or a.kwonlyargs or a.vararg or a.kwarg or a.defaults or [x.arg for x in a.args]!=PARAMS or any(x.annotation is not None for x in a.args):raise ValueError("SIGNATURE")
    if len(f.body)!=1 or not isinstance(f.body[0],ast.Return):raise ValueError("RETURN_ONLY")
    allowed=(ast.Dict,ast.Constant,ast.Name,ast.Load,ast.UnaryOp,ast.Not,ast.Compare,ast.Gt,ast.LtE,ast.Eq,ast.Is,ast.IsNot,ast.NotEq,ast.BoolOp,ast.And,ast.Or)
    for x in ast.walk(f.body[0].value):
        if not isinstance(x,allowed) or isinstance(x,ast.Name) and x.id not in PARAMS:raise ValueError("EXPRESSION")
    if not isinstance(f.body[0].value,ast.Dict) or [x.value if isinstance(x,ast.Constant) else None for x in f.body[0].value.keys]!=["graph_failed","scan_stale","odom_stale"]:raise ValueError("KEYS")
    return code.rstrip()+"\n"
def decode(raw):
    if len(raw)>12000:raise ValueError("RESPONSE_SIZE")
    s=raw.decode().strip()
    if s.startswith("```json\n") and s.endswith("\n```"):s=s[8:-4].strip()
    d=json.JSONDecoder();found=[]
    for i,c in enumerate(s):
        if c!="{":continue
        try:o,n=d.raw_decode(s[i:])
        except ValueError:continue
        if not s[i+n:].strip() and type(o) is dict and set(o)=={"code"} and type(o["code"]) is str:found.append(o["code"])
    if len(found)!=1:raise ValueError("RESPONSE_FORMAT")
    return validate(found[0])
if __name__=="__main__":
    mode,p,out=sys.argv[1:];data=Path(p).read_bytes()
    code=decode(data) if mode=="decode" else validate(data.decode()) if mode=="validate" else None
    if code is None:raise ValueError("MODE")
    Path(out).write_text(code)
    print(hashlib.sha256(code.encode()).hexdigest())
