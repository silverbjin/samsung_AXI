import ast, json, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src/smartdish_service"))
from smartdish_e_product_mode import *
from smartdish_e_arch_session_shadow import manifest
from smartdish_service.product_recovery_fsm import RecoveryFSM

class ModeContract(unittest.TestCase):
    def setUp(self):
        self.env=dict(GITHUB_ACTIONS="true",CI="true",SMARTDISH_E_CI_PRODUCT_OFF="1",ROS_DOMAIN_ID="198",ROS_AUTOMATIC_DISCOVERY_RANGE="LOCALHOST",GZ_PARTITION="smartdish_a04_e_fixture")
        self.e=dict(ai_enabled=False,model_scope=OFF_MODEL,private_model_loaded=False,synthetic_model_loaded=False,model_performance_pass=False,scope=OFF_SCOPE,verdict=OFF_VERDICT)
        self.req=dict(schema_version=2,profile="OWNER_PRODUCT_RECOVERY",request_id="r",table_id="T03",table_wait_s=10,dropoff_wait_s=5,ai_enabled=False)
        self.dds=[dict(topic="request",body=self.req)]
        self.events=[dict(topic="/collection/status",body=dict(request_id="r",state="COMPLETED"))]
        self.ui=[dict(event="request",body=self.req)]
        self.result=dict(completed=True,started=True,ai_enabled=False,staff_test_click=False,preview=False)
    def test_off_admission(self):
        off_ci(self.env,container=True)
        for env in ({**self.env,"WSL_DISTRO_NAME":"Ubuntu"},{**self.env,"ROS_DOMAIN_ID":"195"},{**self.env,"SMARTDISH_E_CI_SYNTHETIC_L2":"1"},{**self.env,"CI":"false"}):
            with self.assertRaises(ValueError):off_ci(env,container=True)
        for kw in (dict(container=False),dict(container=True,owner=True),dict(container=True,fixture=True)):
            with self.assertRaises(ValueError):off_ci(self.env,**kw)
    def test_off_negative_evidence(self):
        with tempfile.TemporaryDirectory() as d:
            def review(**kw):
                args=dict(p=d,evidence=self.e,dds=self.dds,d_events=self.events,ui=self.ui,ui_result=self.result,request_id="r")|kw
                return no_ai_session(**args)
            self.assertEqual(review()["ai_dds_events"],0)
            for kw in (dict(dds=self.dds+[dict(topic="stability",body={})]),dict(d_events=self.events+[dict(topic="/collection/capture_request",body={})]),dict(ui=self.ui+[dict(event="threshold_set_get",body={})]),dict(ui_result=self.result|dict(preview=True)),dict(evidence=self.e|dict(private_model_loaded=True)),dict(dds=[dict(topic="request",body=self.req|dict(ai_enabled=True))])):
                with self.subTest(kw=kw),self.assertRaises(ValueError):review(**kw)
            (Path(d)/"c_predictor_receipt.json").write_text("{}")
            with self.assertRaises(ValueError):review()
    def test_a03_delegated_event_timestamp_envelope(self):
        from smartdish_mvp_off_acceptance_profile import PROFILE,DELEGATED_SCOPE
        e=self.e|dict(mvp_off_acceptance_profile=PROFILE,source_sha="a"*40,run_id="20261206T161716Z-502")
        result=self.result|dict(operator_scope=DELEGATED_SCOPE,automatic_click=True,
                                staff_operator_click=False,threshold_set_get=False,owner_acceptance="REVIEW_REQUIRED")
        mark=dict(event="sentinelx_a03_off_start",steady_s=1.0,body=dict(scope=DELEGATED_SCOPE,
                    source_sha=e["source_sha"],run_id=e["run_id"],table_id="T03",
                    ai_enabled=False,owner_acceptance="HOLD",execution_profile=PROFILE,transport={"ready":True}))
        publish=dict(event="request_transport_at_publish",steady_s=2.0,body={"ready":True})
        request=dict(event="request",steady_s=3.0,body=self.req)
        with tempfile.TemporaryDirectory() as d:
            def review(ui):
                return no_ai_session(d,e,self.dds,self.events,ui,result,"r",owner_off=True)
            self.assertEqual(review([mark,publish,request])["operator_scope"],DELEGATED_SCOPE)
            for bad in ([mark,publish,request|{"steady_s":1.5}],
                        [mark,publish|{"body":{"ready":False}},request],
                        [mark,publish,publish,request]):
                with self.subTest(bad=bad),self.assertRaisesRegex(ValueError,"E_A03_DELEGATED_TRANSPORT"):
                    review(bad)
    def test_scope_not_interchangeable(self):
        audit_mode(self.e,True)
        audit_mode(dict(scope="historical_on"),False)
        for e,off in ((self.e,False),({},True),(self.e|dict(ai_enabled=0),True),(self.e|dict(verdict="ON"),True)):
            with self.assertRaises(ValueError):audit_mode(e,off)
    def test_manifest_only_mode_topics_differ(self):
        sources={"/contact/c000":{}}
        on=manifest(sources);off=manifest(sources,False)
        self.assertEqual([x|dict(required=False) for x in on],[x|dict(required=False) for x in off])
        self.assertEqual({x["topic"] for x,y in zip(on,off) if x["required"]!=y["required"]},{"/collection/"+x for x in AI_TOPICS})
    def test_existing_fsm_off_no_model(self):
        f=RecoveryFSM(model_version=None);self.assertTrue(f.arm("stack",(0.,0.)))
        self.assertFalse(f.handle_request(self.req|dict(ai_enabled=True)))
        self.assertTrue(f.handle_request(self.req));self.assertEqual(f.state,"TO_TABLE")
        self.assertFalse(f.ai_enabled)
if __name__=="__main__":unittest.main()
