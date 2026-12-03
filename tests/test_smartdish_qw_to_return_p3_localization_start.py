import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_a04_launch_overlay import patch_localization_autostart
from smartdish_e_product_manager_gate import explicit_localization_start
FIXTURE="""lifecycle_nodes = ['map_server', 'amcl']
a=Node(name='lifecycle_manager_localization',parameters=[{'autostart':autostart},{'node_names':lifecycle_nodes}])
b=ComposableNode(name='lifecycle_manager_localization',parameters=[{'autostart':autostart},{'node_names':lifecycle_nodes}])
c=Node(name='lifecycle_manager_navigation',parameters=[{'autostart':autostart}])
"""
class LocalStart(unittest.TestCase):
    def test_overlay_only(self):
        s=patch_localization_autostart(FIXTURE)
        self.assertEqual(s.count("'autostart':False"),2)
        self.assertIn("name='lifecycle_manager_navigation',parameters=[{'autostart':autostart}]",s)
    def test_overlay_drift(self):
        with self.assertRaises(RuntimeError):patch_localization_autostart(FIXTURE.replace("'amcl'","'other'"))
    def run_gate(self,*,ready=True,active=False,response=True):
        self.t=0.;self.calls=[];self.receipt={}
        def now():return self.t
        def guard():self.t+=.25
        def startup(seconds):
            self.calls.append(seconds)
            return dict(status="RESPONSE",success=response)
        return explicit_localization_start(lambda:dict(map_ready=ready,amcl_ready=ready,stop=True),
             lambda _:dict(status="RESPONSE",success=active),startup,guard,self.receipt,deadline=5.,now=now)
    def test_once(self):
        self.assertTrue(self.run_gate());self.assertEqual(len(self.calls),1);self.assertEqual(self.receipt["startup_calls"],1)
    def test_no_discovery(self):
        with self.assertRaisesRegex(RuntimeError,"DISCOVERY_TIMEOUT"):self.run_gate(ready=False)
        self.assertEqual(self.calls,[])
    def test_inactive_required(self):
        with self.assertRaisesRegex(RuntimeError,"INACTIVE_UNPROVEN"):self.run_gate(active=True)
        self.assertEqual(self.calls,[])
    def test_no_mutation_retry(self):
        with self.assertRaisesRegex(RuntimeError,"STARTUP_RESPONSE_UNPROVEN"):self.run_gate(response=False)
        self.assertEqual(len(self.calls),1)
if __name__=="__main__":unittest.main()
