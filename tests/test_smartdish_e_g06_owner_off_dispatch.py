"""Execute the exact production session selection and C launch branch, without ROS.
This catches the Owner OFF gap that a CI-only OFF or pure admission test misses.
"""
import ast,os,sys,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock
ROOT=Path(__file__).resolve().parents[1]
def extract(source):
    tree=ast.parse(source)
    fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=="session")
    selection=next(n for n in fn.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=="external" for t in n.targets))
    block=next(n for n in ast.walk(fn) if isinstance(n,ast.If) and any(isinstance(x,ast.Expr) and isinstance(x.value,ast.Call) and isinstance(x.value.func,ast.Name) and x.value.func.id=="phase" and "OWNER_C_PROCESS_BEGIN" in ast.unparse(x) for x in n.body))
    return compile(ast.Module(body=[selection,block],type_ignores=[]),"<production C dispatch>","exec")
SOURCE=(ROOT/"scripts/smartdish_e_product_session.py").read_text()
def run(source,owner,ci_fixture,ai_off,out):
    phases=[];popen=Mock();popen.return_value.poll.return_value=None
    def require(v,msg):
        if not v:raise RuntimeError(msg)
    env={} if ai_off else {"SMARTDISH_E_C_SITE_PACKAGES":str(out)}
    if not ai_off and (owner is not None or ci_fixture is not None):(out/"owner_c_loaded.json").write_text("{}")
    scope=dict(owner=owner,ci_fixture=ci_fixture,ai_off=ai_off,out=out,os=SimpleNamespace(environ=env),Path=Path,
       require=require,phase=phases.append,subprocess=SimpleNamespace(Popen=popen,STDOUT=-2),sys=sys,__file__=str(ROOT/"scripts/smartdish_e_product_session.py"),
       time=SimpleNamespace(monotonic=lambda:1.),json=__import__("json"),e={"source_sha":"a"*40,"run_id":"fixture"},
       fixture=ci_fixture is not None or bool(owner and owner.get("fixture")),valid_model=lambda x:True,spin=lambda:None)
    try:exec(extract(source),scope)
    finally:
        if scope.get("c_log"):scope["c_log"].close()
    return scope,phases,popen
class T(unittest.TestCase):
 def test_owner_off_no_env_no_log_no_child(self):
    with tempfile.TemporaryDirectory() as d:
      out=Path(d);scope,phases,popen=run(SOURCE,{"off":True,"checkpoint":None},None,True,out)
      self.assertIsNone(scope["external"]);self.assertEqual(phases,[]);popen.assert_not_called();self.assertEqual(list(out.iterdir()),[])
 def test_original_owner_off_fault_reproduced(self):
    old=SOURCE.replace("external=None if ai_off else (owner if owner is not None else ci_fixture)","external=owner if owner is not None else ci_fixture").replace("if not ai_off and external is not None:","if external is not None:")
    with tempfile.TemporaryDirectory() as d:
      with self.assertRaisesRegex(KeyError,"SMARTDISH_E_C_SITE_PACKAGES"):run(old,{"off":True,"checkpoint":None},None,True,Path(d))
 def test_ci_off_and_double_unchanged(self):
    for off in (True,False):
      with tempfile.TemporaryDirectory() as d:
        scope,phases,popen=run(SOURCE,None,None,off,Path(d))
        self.assertIsNone(scope["external"]);self.assertEqual(phases,[]);popen.assert_not_called()
 def test_on_external_modes_unchanged(self):
    for owner,fixture,phase in [({"checkpoint":"private.pt"},None,"OWNER_C_PROCESS_BEGIN"),({"checkpoint":"synthetic.pt","fixture":True},None,"OWNER_C_PROCESS_BEGIN"),(None,{"checkpoint":"synthetic.pt"},"CI_SYNTHETIC_C_PROCESS_BEGIN")]:
      with tempfile.TemporaryDirectory() as d:
        scope,phases,popen=run(SOURCE,owner,fixture,False,Path(d))
        self.assertEqual(phases,[phase]);popen.assert_called_once()
        self.assertIn((owner or fixture)["checkpoint"],popen.call_args.args[0])
        self.assertEqual("--ci-fixture" in popen.call_args.args[0],fixture is not None)
 def test_no_prompt_without_newline(self):
    for name in ("smartdish_e_product_owner_once.sh","smartdish_e_product_owner_bootstrap.sh"):
      s=(ROOT/"scripts"/name).read_text()
      self.assertNotIn("read -r -p",s)
      self.assertIn("Enter",s)
if __name__=="__main__":unittest.main()
