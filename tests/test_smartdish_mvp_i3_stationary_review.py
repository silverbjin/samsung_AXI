import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_mvp_i3_stationary_review import review_core,SCOPE,CANDIDATE_PARAMS
P="a"*40;R="20261204T235500Z-306024";D="b"*64
class Tests(unittest.TestCase):
    def fixture(self):
        r=dict(source_sha=P,run_id=R,scope=SCOPE,native_binary_sha256=D,claim_id="x")
        e=dict(source_sha=P,run_id=R,mvp_i3_stationary_admission=r.copy(),motion_authorized=False,ai_enabled=False,product_acceptance=False,goal_pass=False,navigate_to_pose_goals_sent=0,velocity_commands_published=0,p3_runtime_preflight=dict(motion_authorized=False),moving=dict(nav_quiescent=True),stationary=dict(cmd_nonzero_count=0,stop_verified=True),mvp_i3_live_batch=dict(configuration=dict(live=dict(actual=1500,expected=1500,match=True,source_sha=P,run_id=R),profile=dict(candidate_params=CANDIDATE_PARAMS))))
        w=r|dict(nav_goals=0,direct_velocity=0,start_ns=1,end_ns=30000000001)
        n=dict(status="COMPLETE",qos_events=0,received=8,committed=8)
        t=dict(source_sha=P,run_id=R,error=None,fault=None,accepted=8)
        return [e,w,r,n,t,dict(error=None,high_water_chunks=1,capacity_chunks=128),dict(source_sha=P,run_id=R,scope=SCOPE,depth=16,elapsed_s=.25),"MVP_I3_LIVE_DEPTH=16\n",D]
    def test_exact(self):self.assertEqual(review_core(*self.fixture())["received"],8)
    def test_motion(self):
        a=self.fixture();a[0]["navigate_to_pose_goals_sent"]=1
        with self.assertRaisesRegex(ValueError,"SCOPE"):review_core(*a)
    def test_depth(self):
        a=self.fixture();a[7]="MVP_I3_DIAGNOSTIC_DEPTH=16"
        with self.assertRaisesRegex(ValueError,"ACTIVATION"):review_core(*a)
    def test_loss_event(self):
        a=self.fixture();a[3]["qos_events"]=1
        with self.assertRaisesRegex(ValueError,"NATIVE"):review_core(*a)
    def test_wrong_mppi(self):
        a=self.fixture();a[0]["mvp_i3_live_batch"]["configuration"]["live"]["actual"]=2000
        with self.assertRaisesRegex(ValueError,"MPPI"):review_core(*a)
if __name__=="__main__":unittest.main()
