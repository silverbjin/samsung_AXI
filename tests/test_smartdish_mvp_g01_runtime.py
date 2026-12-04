import sys, unittest, types
from pathlib import Path
from unittest.mock import Mock
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_mvp_g01_runtime import requested, MVPPhase, FLAG
from smartdish_mvp_g01_camera import CapturePermit

class TestMVPWiring(unittest.TestCase):
    def test_admission(self):
        env={FLAG:"MVP_LIGHT","CI":"true","GITHUB_ACTIONS":"true","GITHUB_REF_NAME":"feat/smartdish-mvp-runtime-lightweight"}
        kw=dict(product=True,owner=None,p3=False,ci_fixture=False,container=True)
        self.assertTrue(requested(env,**kw))
        self.assertFalse(requested({},**kw))
        self.assertFalse(requested({FLAG:"QA_FULL"},**kw))
        for diff in (dict(product=False),dict(owner={}),dict(p3=True),dict(ci_fixture=True),dict(container=False)):
            with self.assertRaisesRegex(RuntimeError,"RUNTIME_SCOPE"):requested(env,**(kw|diff))
        for diff in ({"SMARTDISH_E_QW08_CAMERA_MODE":"TRIGGERED"},{"GITHUB_REF_NAME":"main"},{"WSL_DISTRO_NAME":"Ubuntu"}):
            with self.assertRaisesRegex(RuntimeError,"RUNTIME_SCOPE"):requested(env|diff,**kw)
    def fixture(self,off=True):
        p=MVPPhase.__new__(MVPPhase)
        p.ai_off=off;p.trigger_count=0;p.request=p.pending=p.result=None
        p.observer=types.SimpleNamespace(error=None,lost=0,frames={})
        p.runtime=types.SimpleNamespace(physics=types.SimpleNamespace(cache=types.SimpleNamespace(frames=[])))
        p.permit=CapturePermit("AI_OFF" if off else "AI_ON_FIXTURE")
        return p
    def test_off_no_capture_and_quiet(self):
        p=self.fixture()
        p.tick()
        self.assertEqual(p.finish_mission()["trigger_count"],0)
        with self.assertRaisesRegex(RuntimeError,"OFF_CAPTURE_FORBIDDEN"):p.enqueue({"capture_id":"x"})
        with self.assertRaisesRegex(RuntimeError,"LEGACY_LOAD_TRIGGER_FORBIDDEN"):p.capture()
        p.observer.frames[1]="x"
        with self.assertRaisesRegex(RuntimeError,"UNSOLICITED"):p.tick()
    def test_duplicate_and_extra_frames(self):
        p=self.fixture(False)
        p.enqueue({"capture_id":"one"});p.enqueue({"capture_id":"one"})
        with self.assertRaisesRegex(RuntimeError,"CONFLICT"):p.enqueue({"capture_id":"two"})
        p.trigger_count=1
        p.observer.frames.update({1:"x",2:"y"})
        with self.assertRaisesRegex(RuntimeError,"EXTRA_FRAME"):p.monitor()
    def test_d_authority_precedes_trigger(self):
        p=self.fixture(False);p.enqueue({"capture_id":"one","request_id":"r"})
        p.runtime.armed=True;p.runtime.current_request_id="r"
        p.runtime.nav=types.SimpleNamespace(active=None,locked=False)
        p.runtime.transfer=types.SimpleNamespace(locked=False)
        p.runtime.clock_fault=False;p.runtime.closed_requests=set();p.runtime.cm_active=lambda:True
        p.runtime.physics.callback_error=None;p.runtime.physics.stop=types.SimpleNamespace(verified=lambda _:True)
        p.authorize=lambda _:0.
        p.pub=Mock()
        with self.assertRaisesRegex(RuntimeError,"D_CAPTURE_AUTHORITY"):p.tick()
        p.pub.publish.assert_not_called()
if __name__=="__main__":unittest.main()
