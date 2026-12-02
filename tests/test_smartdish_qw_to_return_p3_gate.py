import copy,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import smartdish_qw_to_return_p3_gate as p
class P3Gate(unittest.TestCase):
    def arms(self):
        route=p.route_geometry([(0,0),(0,0),(1,0),(2,0)])
        fp={k:"fixed" for k in p.FINGERPRINT_KEYS};fp.update(rviz_fps=10,perf_profile="ACCEPT")
        return [dict(mode=m,run_id=str(i),source_sha="a"*40,goal_uuid=f"{i+1:032x}",archive_sha256="b"*64,
          scope="P3_INDEPENDENT_ROUTE_DIAGNOSTIC",product_acceptance=False,ai_enabled=False,
          fingerprint=copy.deepcopy(fp),leg="TO_RETURN",destination_id="DISH_RETURN",start_station="T03",
          stop_review="RAW_STOP_DWELL_REPLAY_PASS",physical_review="P3_ECM_ROUTE_PASS",safety_review="P3_SAFETY_CHAIN_PASS",
          direct_velocity_commands=0,loaded_entity_ids=[1,2,3] if m=="LOADED" else [],
          route=copy.deepcopy(route),rtf=dict(samples=100,native_real_to_steady=1.,native_rtf=v))
          for i,(m,v) in enumerate(zip(p.ORDER,[.34,.60,.59,.35]))]
    def test_effect(self):
        self.assertEqual(p.compare(self.arms())["decision"],"PAYLOAD_ROUTE_COST_REPRODUCED")
    def test_drift(self):
        a=self.arms();a[3]["rtf"]["native_rtf"]=.4
        self.assertEqual(p.compare(a)["decision"],"HOLD_REPEAT_DRIFT")
    def test_route_mismatch(self):
        a=self.arms();a[1]["route"]=p.route_geometry([(0,0),(1,1),(2,0)])
        self.assertEqual(p.compare(a)["decision"],"HOLD_ROUTE_MISMATCH")
    def test_safety(self):
        a=self.arms();a[1]["direct_velocity_commands"]=1
        with self.assertRaises(ValueError):p.compare(a)
    def test_source_drift(self):
        a=self.arms();a[1]["source_sha"]="c"*40
        with self.assertRaises(ValueError):p.compare(a)
    def test_reference_not_arm(self):
        a=self.arms();a[0]["scope"]="R08_LOADED_REFERENCE_ONLY_NOT_P3_ARM"
        with self.assertRaises(ValueError):p.compare(a)
    def test_repeated_points(self):
        r=p.route_geometry([(0,0),(0,0),(2,0),(2,0)])
        self.assertEqual(r["length_m"],2);self.assertEqual(r["resampled"][50],[1.,0.])
if __name__=="__main__":unittest.main()
