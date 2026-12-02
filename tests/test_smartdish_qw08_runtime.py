import sys,unittest,tempfile,types
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_qw08_runtime import *
from test_smartdish_qw02_camera_policy import XML
class Tests(unittest.TestCase):
    def test_scope(self):
        self.assertIsNone(mode({},None,False))
        env={FLAG:"TRIGGERED","SMARTDISH_E_MODEL_MODE":"off","SMARTDISH_E_SENTINELX_OFF_PROFILE":"QW03_05_NATIVE","SMARTDISH_E_SENTINELX_DEV_OFF":"1"}
        self.assertEqual(mode(env,{},True),"TRIGGERED")
        for owner,off in ((None,True),({},False)):
            with self.assertRaisesRegex(RuntimeError,"SCOPE"):mode(env,owner,off)
        env[FLAG]="other"
        with self.assertRaisesRegex(RuntimeError,"SCOPE"):mode(env,{},True)
    def test_overlay(self):
        for kind in MODES:
            with tempfile.TemporaryDirectory() as d:
                p=Path(d)/"robot.sdf";p.write_text(XML);bridge=[dict(ros_topic_name="/scan")]
                r=overlay(p,bridge,kind)
                self.assertEqual((r["width"],r["height"]),(640,480))
                self.assertEqual(len(bridge),1+(kind=="TRIGGERED"))
                self.assertEqual(r["source_sdf_sha256"],sha(p.with_name("transfer_robot.qw08_baseline.sdf")))
                if kind=="TRIGGERED":
                    self.assertEqual(bridge[-1]["direction"],"ROS_TO_GZ")
                    t=ET.parse(p).getroot()
                    cam=next(x for x in t.iter("sensor") if x.get("name")=="smartdish_tray_rgb").find("camera")
                    for k in ("triggered","trigger_topic"):cam.remove(cam.find(k))
                    self.assertEqual(ET.tostring(t),ET.tostring(ET.fromstring(XML)))
                else:self.assertEqual(p.read_text(),XML)
    def fixture(self):
        ack=dict(operation="LOAD",status="ACK",tray_count=3,location="ON_ROBOT",request_id="r",stack_id="s",transfer_id="t",event_sim_ns=42,receipt_sha256="a"*64)
        nav=dict(destination_id="T03",leg="TO_TABLE",terminal_status="SUCCEEDED",stop_verified=True,request_id="r",goal_uuid="g")
        t=types.SimpleNamespace(journal=types.SimpleNamespace(load_receipt=lambda *args:(ack,{"evidence":{"navigation":dict(nav)}})),arrival_uuid="g",stage="ON_ROBOT",load_request="r",locked=False)
        r=types.SimpleNamespace(transfer=t,nav=types.SimpleNamespace(last_receipt=nav,active=None,locked=False),clock_fault=False,closed_requests=set(),cm_active=lambda:True,physics=types.SimpleNamespace(callback_error=None,stop=types.SimpleNamespace(verified=lambda now:True)))
        return r,ack
    def test_actual_receipt_binding(self):
        r,a=self.fixture();self.assertEqual(load_identity(r,a)["arrival_uuid"],"g")
        for key,val in (("destination_id","HOME"),("stop_verified",False),("goal_uuid","bad"),("request_id","other")):
            r,a=self.fixture();r.nav.last_receipt[key]=val
            with self.assertRaisesRegex(RuntimeError,"BINDING"):load_identity(r,a)
    def test_fail_closed_guard(self):
        r,a=self.fixture();guard(r,"r")
        for key,val in (("clock_fault",True),("closed_requests",{"r"}),("cm_active",lambda:False)):
            r,a=self.fixture();setattr(r,key,val)
            with self.assertRaisesRegex(RuntimeError,"STOP_OR_AUTHORITY"):guard(r,"r")
        r,a=self.fixture();r.nav.active=object()
        with self.assertRaisesRegex(RuntimeError,"STOP_OR_AUTHORITY"):guard(r,"r")
    def test_nonblocking_discovery(self):
        class Proc:
            rc=None
            def poll(self):return self.rc
            def terminate(self):self.rc=-15
            def kill(self):self.rc=-9
        now=[0.];calls=[]
        def spawn(args,**kw):
            p=Proc();calls.append(p)
            kw["stdout"].write("Publishers [Address, Message Type]:\\nSubscribers [Address, Message Type]:\\n tcp://local gz.msgs.Boolean\\n".replace("\\n","\n"));kw["stdout"].flush()
            return p
        with tempfile.TemporaryDirectory() as d:
            p=TriggerDiscovery(Path(d),spawn,lambda:now[0])
            self.assertFalse(p.poll());self.assertFalse(p.poll());self.assertEqual(len(calls),1)
            now[0]=8.;self.assertFalse(p.poll());self.assertEqual(calls[0].rc,-15)
            self.assertFalse(p.poll());self.assertFalse(p.poll());self.assertEqual(len(calls),2)
            calls[1].rc=0;self.assertTrue(p.poll());self.assertTrue(p.poll())
            self.assertEqual(p.attempts,2);self.assertTrue((Path(d)/"qw08_trigger_topic.txt").is_file())
    def test_publisher_only_does_not_pass(self):
        class Proc:
            def poll(self):return 0
        def spawn(args,**kw):
            kw["stdout"].write("Publishers gz.msgs.Boolean\nSubscribers [Address, Message Type]:\n");kw["stdout"].flush()
            return Proc()
        with tempfile.TemporaryDirectory() as d:
            p=TriggerDiscovery(Path(d),spawn)
            for i in range(6):self.assertFalse(p.poll())
            with self.assertRaisesRegex(RuntimeError,"EXHAUSTED"):p.poll()
if __name__=="__main__":unittest.main()
