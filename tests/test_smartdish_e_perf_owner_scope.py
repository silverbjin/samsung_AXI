"""Owner integration scope fixtures. No actual robot commands."""
import json,os,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_e_arch_session_shadow import SessionShadow
class TestOwnerPerfScope(unittest.TestCase):
    def make(self,root,ai=False,owner=None):
        return SessionShadow(root,"a"*40,"run",{
            "/smartdish/a04/contact/c000":{},"/smartdish/a04/contact/c025":{},"/other":{}},
            safety=True,ai_enabled=ai,owner_observation=owner)
    def test_default_no_child(self):
        with tempfile.TemporaryDirectory() as d,patch.dict(os.environ,{},clear=True):
            s=self.make(d,owner={});s.start_performance_probe();self.assertIsNone(s.perf)
            self.assertEqual(list(Path(d).iterdir()),[])
    def test_owner_off_exact_partition(self):
        with tempfile.TemporaryDirectory() as d,patch.dict(os.environ,{"SMARTDISH_E_PERF_NATIVE":"1","GZ_PARTITION":"smartdish_a04_owner_run"},clear=True),patch("smartdish_e_perf_probe.ProbeChild") as child:
            s=self.make(d,owner={});s.start_performance_probe()
            child.assert_called_once_with(Path(d).resolve(),"a"*40,"run","restaurant",["/smartdish/a04/contact/c000","/smartdish/a04/contact/c025"])
            child.return_value.start.assert_called_once()
            self.assertEqual(s.children,{})
    def test_wrong_scope_holds(self):
        for ai,owner,partition in [(True,{},"smartdish_a04_owner_run"),(False,None,"smartdish_a04_owner_run"),(False,{},"wrong")]:
            with tempfile.TemporaryDirectory() as d,patch.dict(os.environ,{"SMARTDISH_E_PERF_NATIVE":"1","GZ_PARTITION":partition},clear=True),patch("smartdish_e_perf_probe.ProbeChild") as child:
                s=self.make(d,ai=ai,owner=owner);s.start_performance_probe();child.assert_not_called()
                self.assertEqual(json.loads((Path(d)/"perf_native_start_error.json").read_text())["status"],"PERF_DIAGNOSTIC_HOLD")
if __name__=="__main__":unittest.main()
