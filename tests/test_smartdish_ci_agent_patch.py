import json,subprocess,tempfile,unittest
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_ci_agent_patch import prepare,strict_profile_patch,pure_profile
class PatchGate(unittest.TestCase):
 def setUp(self):
    self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);subprocess.run(["git","init","-q",self.root],check=True)
    self.p="tests/fixtures/smartdish_ci_agent_probe.py"
    for p,t in [(self.p,"def add(a,b):\n    return a-b\n"),(".github/workflows/main.yml","name: old\n")]:
      f=self.root/p;f.parent.mkdir(parents=True,exist_ok=True);f.write_text(t)
    self.git("add",".");self.git("-c","user.name=fixture","-c","user.email=fixture@example.com","commit","-qm","base")
    self.sha=self.git("rev-parse","HEAD").strip()
 def tearDown(self):self.tmp.cleanup()
 def git(self,*a):return subprocess.check_output(["git","-C",str(self.root),*a],text=True)
 def response(self,patch,status="PATCH"):
    return dict(status=status,first_fault="fixture",hypothesis="replace subtraction",evidence="test",impact="fixture only",verification="AST",patch=patch)
 def patch(self,path=None):
    p=path or self.p
    return f"diff --git a/{p} b/{p}\n--- a/{p}\n+++ b/{p}\n@@ -1,2 +1,2 @@\n def add(a,b):\n-    return a-b\n+    return a+b\n"
 def test_probe(self):self.assertEqual(prepare(self.root,self.response(self.patch()),"probe",self.sha)["status"],"PROBE_PATCH_PASS")
 def test_path_denied(self):
    with self.assertRaisesRegex(ValueError,"AGENT_PATH_DENIED"):prepare(self.root,self.response(self.patch(".github/workflows/main.yml")),"probe",self.sha)
 def test_actual_probe_denied(self):
    with self.assertRaisesRegex(ValueError,"AGENT_PATH_DENIED"):prepare(self.root,self.response(self.patch()),"actual",self.sha)
 def test_hold(self):self.assertEqual(prepare(self.root,self.response("","HOLD"),"probe",self.sha)["status"],"HOLD")
 def test_wrong_pin(self):
    with self.assertRaisesRegex(ValueError,"AGENT_SOURCE"):prepare(self.root,self.response(self.patch()),"probe","a"*40)
 def test_hold_patch(self):
    with self.assertRaisesRegex(ValueError,"AGENT_HOLD_WITH_PATCH"):prepare(self.root,self.response(self.patch(),"HOLD"),"probe",self.sha)
 def test_mode_change(self):
    with self.assertRaisesRegex(ValueError,"AGENT_PATCH_METADATA"):prepare(self.root,self.response(self.patch().replace("--- a/","old mode 100644\nnew mode 100755\n--- a/")),"probe",self.sha)
 def test_profile_bad_hunk_count(self):
    p="scripts/smartdish_e_perf_profile.py"
    diff=f"diff --git a/{p} b/{p}\n--- a/{p}\n+++ b/{p}\n@@ -1,1 +1,1 @@\n-x=0\n+x=1\n+y=2\n"
    with self.assertRaisesRegex(ValueError,"PERF_PATCH_HUNK_COUNT"):strict_profile_patch(diff)
 def test_profile_no_side_effect_import(self):
    p=self.root/"candidate.py";p.write_text("import os\ndef resolve(profile,ai_mode,source_sha,run_id):\n    return {}\n")
    with self.assertRaisesRegex(ValueError,"PERF_PURE_IMPORT"):pure_profile(p)
 def test_diagnose_cannot_patch(self):
    with self.assertRaisesRegex(ValueError,"AGENT_PATH_DENIED"):prepare(self.root,self.response(self.patch()),"perf_diagnose",self.sha)
if __name__=="__main__":unittest.main()
