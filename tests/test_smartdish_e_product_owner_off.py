"""Pure Owner OFF admission, no WSL impersonation or private model access."""
import sys,ast,unittest,subprocess,os,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/"scripts"))
from smartdish_e_product_owner_scope import check_identity,owner_request
from smartdish_e_product_mode import audit_mode,no_ai_session,OFF_SCOPE,OFF_VERDICT,OFF_MODEL,OWNER_OFF_SCOPE,OWNER_OFF_VERDICT
from smartdish_e_product_owner_off_ui import result_for
PIN="a"*40;RUN="20261201T010000Z-1"
def env():
    return dict(WSL_DISTRO_NAME="Ubuntu",DISPLAY=":0",SMARTDISH_E_OWNER_PRODUCT_RUN=RUN,
        SMARTDISH_E_SOURCE_SHA=PIN,SMARTDISH_E_OWNER_RELEASE_SHA=PIN,GZ_PARTITION="smartdish_a04_owner_"+RUN,
        SMARTDISH_E_OWNER_CONSENT="YES-E-OFF-TEST-GO",SMARTDISH_E_MODEL_MODE="off",ROS_DOMAIN_ID="80")
def req():return dict(schema_version=2,profile="OWNER_PRODUCT_RECOVERY",table_id="T03",ai_enabled=False,table_wait_s=10,dropoff_wait_s=5,request_id="request")
class T(unittest.TestCase):
    def test_off_explicit_local_identity(self):
        check_identity(env(),"WSL2-microsoft",True,PIN,RUN)
        for patch in (dict(CI="true"),dict(GITHUB_ACTIONS="true"),dict(SMARTDISH_E_OWNER_RELEASE_SHA="b"*40),dict(SMARTDISH_E_OWNER_CONSENT="YES-E-PRODUCT-GO"),dict(SMARTDISH_C_V1_CHECKPOINT="/private/secret.pt"),dict(SMARTDISH_E_CI_PRODUCT_OFF="1"),dict(SMARTDISH_E_C_SITE_PACKAGES="/tmp/x"),dict(SMARTDISH_E_FIXTURE_SHA="a"*64)):
            with self.assertRaises(RuntimeError):check_identity(env()|patch,"WSL2-microsoft",True,PIN,RUN)
        with self.assertRaises(RuntimeError):check_identity(env(),"Linux",True,PIN,RUN)
        with self.assertRaises(RuntimeError):check_identity(env(),"WSL2-microsoft",False,PIN,RUN)
    def test_request_mode_distinct(self):
        d=req();self.assertTrue(owner_request(d,ai_enabled=False));self.assertFalse(owner_request(d))
        self.assertTrue(owner_request(d|{"ai_enabled":True}));self.assertFalse(owner_request(d|{"ai_enabled":True},ai_enabled=False))
        self.assertFalse(owner_request(d|{"table_wait_s":11},ai_enabled=False))
    def test_qa_scope_no_cross_mode(self):
        a=dict(ai_enabled=False,scope=OWNER_OFF_SCOPE,verdict=OWNER_OFF_VERDICT)
        b=dict(ai_enabled=False,scope=OFF_SCOPE,verdict=OFF_VERDICT)
        audit_mode(a,True,owner_off=True);audit_mode(b,True)
        for e,mode,own in [(a,True,False),(b,True,True),(a,False,False),(b,False,False)]:
            with self.assertRaises(ValueError):audit_mode(e,mode,owner_off=own)
    def test_owner_off_result_and_evidence(self):
        d=req();ui=[dict(event="request",body=d)];result=result_for(ui,"COMPLETED")
        e=dict(ai_enabled=False,model_scope=OFF_MODEL,private_model_loaded=False,synthetic_model_loaded=False,model_performance_pass=False)
        dds=[dict(topic="request",body=d)];events=[dict(topic="/collection/status",body=dict(request_id=d["request_id"],state="COMPLETED"))]
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);self.assertTrue(no_ai_session(p,e,dds,events,ui,result,d["request_id"],owner_off=True)["owner_off"])
            with self.assertRaises(ValueError):no_ai_session(p,e,dds,events,ui,result|{"automatic_click":True},d["request_id"],owner_off=True)
            with self.assertRaises(ValueError):no_ai_session(p,e,dds+[dict(topic="stability",body={})],events,ui,result,d["request_id"],owner_off=True)
            self.assertFalse(result_for([],"COMPLETED")["completed"]);self.assertFalse(result_for(ui,"ABORTED")["completed"])
    def test_delegated_off_evidence(self):
        d=req();e=dict(ai_enabled=False,model_scope=OFF_MODEL,private_model_loaded=False,synthetic_model_loaded=False,model_performance_pass=False,source_sha=PIN,run_id=RUN)
        mark=dict(scope="SENTINELX_DEV_OFF",source_sha=PIN,run_id=RUN,table_id="T03",ai_enabled=False,owner_acceptance="HOLD",transport=dict(ready=True))
        ui=[dict(event="sentinelx_dev_off_start",steady_s=1,body=mark),dict(event="request_transport_at_publish",steady_s=2,body=dict(ready=True)),dict(event="request",steady_s=3,body=d)]
        result=result_for(ui,"COMPLETED",True)
        dds=[dict(topic="request",body=d)];events=[dict(topic="/collection/status",body=dict(request_id=d["request_id"],state="COMPLETED"))]
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)
            def check(u=ui,r=result,ev=e):return no_ai_session(p,ev,dds,events,u,r,d["request_id"],owner_off=True)
            self.assertEqual(check()["operator_scope"],"SENTINELX_DEV_OFF")
            self.assertEqual(check()["owner_acceptance"],"REVIEW_REQUIRED")
            for u,r,ev in [(ui[1:],result,e),(ui,result|{"automatic_click":False},e),(ui,result,e|{"run_id":"wrong"}),(ui[:1]+[ui[1]|{"body":{"ready":False}}]+ui[2:],result,e),(ui+[ui[0]],result,e)]:
                with self.assertRaises(ValueError):check(u,r,ev)
    def test_delegated_profile_scope(self):
        from smartdish_e_sentinelx_off_profile import profile,D,QW,PROFILE_FLAG
        e={k:"1" for k in ("SMARTDISH_E_RTF80_OWNER_NATIVE_RECORDER","SMARTDISH_E_RTF05_OFFLINE_TF","SMARTDISH_E_RTF06_TF_INGRESS","SMARTDISH_E_RTF07_PASSIVE_RVIZ")}
        self.assertEqual(profile(e),D)
        with self.assertRaises(RuntimeError):profile(e|{"SMARTDISH_E_RTF80_OWNER_NATIVE_CONTACT":"1"})
        q=e|{PROFILE_FLAG:QW,"SMARTDISH_E_RTF80_OWNER_NATIVE_CONTACT":"1","SMARTDISH_E_QW02_RVIZ_FPS":"10"}
        self.assertEqual(profile(q),QW)
        for k,v in ((PROFILE_FLAG,"ANY"),("SMARTDISH_E_RTF80_OWNER_NATIVE_CONTACT","0"),("SMARTDISH_E_QW02_RVIZ_FPS","30"),("SMARTDISH_E_RTF80_OWNER_NATIVE_RECORDER","0")):
            with self.assertRaises(RuntimeError):profile(q|{k:v})
    def test_release_pin_refused_before_platform(self):
        for file,envname in [("smartdish_e_product_owner_bootstrap.sh","SMARTDISH_E_BOOTSTRAP_SHA"),("smartdish_e_product_owner_once.sh","SMARTDISH_E_SOURCE_SHA")]:
            r=subprocess.run(["bash",str(ROOT/"scripts"/file),"--off-test"],env=os.environ|{envname:PIN,"SMARTDISH_E_OWNER_RELEASE_SHA":"b"*40},capture_output=True,text=True)
            self.assertEqual(r.returncode,2);self.assertIn("EXPLICIT",r.stdout)
    def test_owner_ui_has_only_one_scoped_start_and_no_ai_subscriber(self):
        src=(ROOT/"scripts/smartdish_e_product_owner_off_ui.py").read_text();tree=ast.parse(src)
        calls=[x for x in ast.walk(tree) if isinstance(x,ast.Call) and isinstance(x.func,ast.Attribute) and x.func.attr=="invoke"]
        self.assertEqual(len(calls),1);self.assertEqual(ast.unparse(calls[0]),"view.start_button.invoke()")
        self.assertIn("if delegated and not invoked",src)
        self.assertNotIn("AsyncParameterClient",src);self.assertNotIn("image_raw",src);self.assertNotIn("APPROVE_CONTINUE",src)
if __name__=="__main__":unittest.main()
