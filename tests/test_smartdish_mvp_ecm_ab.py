import copy,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_mvp_ecm_ab import *
A="20261204T060000Z-1";B="20261204T060001Z-2"
def release():
    return dict(sentinelx_profile="MVP_LIGHT_INTEGRATED",run_id=None,product_acceptance=False,
                ecm_comparison=dict(scope=SCOPE,arms=dict(A_ON=A,B_OFF=B)))
def receipt(arm):
    a=arm=="A_ON";m=dict(native_rtf=.5 if a else .6,steady_rtf=.5 if a else .6,samples=100)
    l=dict(terminal="SUCCEEDED",stop_review="RAW_STOP_DWELL_REPLAY_PASS",safety_review="DIAGNOSTIC_LIVE_GUARDS_PASS",
           points=[[0,0],[1,0]],goal_uuid=("1" if a else "2")*32,rtf=m)
    f={k:"same" for k in FINGERPRINT_KEYS}|dict(rviz_fps=10,profile="MVP_LIGHT_INTEGRATED")
    return dict(scope=SCOPE,arm=arm,run_id=A if a else B,source_sha="a"*40,archive_sha256=("1" if a else "2")*64,
                archive_index_verified=True,product_acceptance=False,owner_acceptance="HOLD",motion_authorization="NONE",
                ai_enabled=False,direct_velocity_commands=0,detailed_ecm=a,fingerprint=f,legs={k:(copy.deepcopy(l)|{"goal_uuid":str(i+(1 if a else 4))*32}) for i,k in enumerate(LEGS)},all_active=dict(rtf=m))
class ECMAB(unittest.TestCase):
    def test_exact_two_arms(self):
        self.assertTrue(arm_for_run(release(),A)["detailed_ecm"])
        self.assertFalse(arm_for_run(release(),B)["detailed_ecm"])
        with self.assertRaises(ValueError):arm_for_run(release(),"unknown")
    def test_legacy(self):
        self.assertIsNone(arm_for_run(dict(run_id=A),A))
        with self.assertRaises(ValueError):arm_for_run(dict(run_id=A),B)
    def test_duplicate_run(self):
        r=release();r["ecm_comparison"]["arms"]["B_OFF"]=A
        with self.assertRaises(ValueError):pair(r)
    def test_wrong_profile(self):
        r=release();r["sentinelx_profile"]="MVP_ECM_DIAG"
        with self.assertRaises(ValueError):pair(r)
    def test_detail_files(self):
        detail_files_ok(True,True,True);detail_files_ok(False,False,False)
        for c in [(True,True,False),(False,False,True),(False,True,True)]:
            with self.assertRaises(ValueError):detail_files_ok(*c)
    def test_sequential_terminal(self):
        require_previous_terminal(release(),"a"*40,A,None,False)
        with self.assertRaises(ValueError):require_previous_terminal(release(),"a"*40,B,None,False)
        require_previous_terminal(release(),"a"*40,B,dict(source_sha="a"*40,run_id=A,exit_code=1,consent_entered=True),True)
    def test_reverse_requires_the_exact_off_terminal_before_on(self):
        r=dict(release(),local_runtime=REVERSE_SCHEDSTAT)
        pin="a"*40
        require_previous_terminal(r,pin,B,None,False)
        prior=dict(source_sha=pin,run_id=B,exit_code=1,consent_entered=True)
        with self.assertRaisesRegex(ValueError,"PREVIOUS_TERMINAL_REQUIRED"):
            require_previous_terminal(r,pin,A,dict(prior,run_id=A),True)
        with self.assertRaisesRegex(ValueError,"PREVIOUS_TERMINAL_REQUIRED"):
            require_previous_terminal(r,pin,A,prior,False)
        require_previous_terminal(r,pin,A,prior,True)
    def test_matched(self):
        x=compare(receipt("A_ON"),receipt("B_OFF"))
        self.assertEqual(x["decision"],"MATCHED_AB_DIAGNOSTIC")
        self.assertAlmostEqual(x["all_active"]["effect_pp"],10)
        self.assertFalse(x["product_acceptance"])
    def test_partial_red(self):
        a,b=receipt("A_ON"),receipt("B_OFF");b["legs"]["TO_RETURN"]["terminal"]="CANCELED"
        x=compare(a,b);self.assertIsNone(x["all_active"]);self.assertEqual(x["legs"]["TO_RETURN"]["decision"],"HOLD_INCOMPLETE_OR_UNQUALIFIED_LEG")
    def test_route_mismatch(self):
        a,b=receipt("A_ON"),receipt("B_OFF");b["legs"]["TO_HOME"]["points"]=[[0,0],[1.2,0]]
        x=compare(a,b);self.assertIsNone(x["all_active"]);self.assertIsNone(x["legs"]["TO_HOME"]["effect_pp"])
    def test_config_drift(self):
        a,b=receipt("A_ON"),receipt("B_OFF");b["fingerprint"]["params"]="other"
        with self.assertRaisesRegex(ValueError,"CONFIG_DRIFT"):compare(a,b)
    def test_world_normalization(self):
        pin="a"*40
        def world(run,flag):
            return ('<sdf><world><plugin name="smartdish::A04Observer"><output>/home/x/'+pin+'/runs/'+run+
                    '/a04_live/session/ecm</output>'+flag+'<pose_transport_diagnostics>true</pose_transport_diagnostics></plugin></world></sdf>').encode()
        on=world(A,"");off=world(B,"<detailed_ecm>false</detailed_ecm>")
        self.assertEqual(normalized_world(on,pin,A,True),normalized_world(off,pin,B,False))
        with self.assertRaises(ValueError):normalized_world(off,pin,B,True)
        with self.assertRaises(ValueError):normalized_world(off,pin,A,False)
    def test_duplicate_goal(self):
        a,b=receipt("A_ON"),receipt("B_OFF")
        b["legs"]["TO_RETURN"]["goal_uuid"]=b["legs"]["TO_TABLE"]["goal_uuid"]
        with self.assertRaisesRegex(ValueError,"GOAL_UUID"):compare(a,b)
    def test_wrong_native_clock(self):
        a,b=receipt("A_ON"),receipt("B_OFF");b["legs"]["TO_TABLE"]["rtf"]["steady_rtf"]=.2
        with self.assertRaisesRegex(ValueError,"RTF"):compare(a,b)
if __name__=="__main__":unittest.main()
