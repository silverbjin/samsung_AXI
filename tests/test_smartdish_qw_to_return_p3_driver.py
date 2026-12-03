import sys,unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_qw_to_return_p3_driver import RouteDriver,numeric_ack,SCOPE

class DriverTests(unittest.TestCase):
    def test_wire_ack(self):
        self.assertEqual(numeric_ack({"entity_ids":["10","11","12"]})["entity_ids"],[10,11,12])
        for ids in ([1,2,3],["01","2","3"],["0","2","3"],["1","x","3"]):
            with self.assertRaises(RuntimeError):numeric_ack({"entity_ids":ids})
    def fixture(self,arm="A1_EMPTY"):
        n=NS(active=None,locked=False,client=NS(server_is_ready=lambda:True))
        ctl=NS(initial={"tray_count":0,"table_count":3},stage="TABLE",loaded_ids=None,
               active=False,locked=False,journal=NS(locked=False,path=NS(exists=lambda:False)),can_start_leg=lambda _:True)
        rt=NS(armed=False,nav=n,transfer=ctl,preflight=lambda:True,physics=NS(stop=NS(verified=lambda _:True)),
              deferred_goal=NS(clear=Mock()))
        w=NS(active=False,diagnostics=None)
        e={"scope":SCOPE,"product_acceptance":False,"ai_enabled":False,"motion_authorized":False,
           "navigate_to_pose_goals_sent":0,"moving":{}}
        guard=Mock()
        d=RouteDriver(arm=arm,request_id="p3-test",runtime=rt,witness=w,trace=Mock(),shadow=Mock(),
                      evidence=e,state={},clock=[1],guard=guard,stationary_ready=lambda _:True,
                      persist=Mock(),profile="test",timing=NS(nav_wall_s=480),now=lambda:1.)
        return d
    def request(self,d):
        d.seq.authorize("TO_TABLE","T03")
        return {"request_id":"p3-test","leg":"TO_TABLE","destination_id":"T03"}
    def test_presend_guard(self):
        d=self.fixture()
        self.assertTrue(d.before_send(self.request(d)))
        d.guard.assert_called_once_with(send=True)
    def test_guard_failure(self):
        d=self.fixture()
        d.guard.side_effect=RuntimeError("STALE")
        with self.assertRaisesRegex(RuntimeError,"STALE"):d.before_send(self.request(d))
    def test_empty_mutation(self):
        d=self.fixture()
        d.ctl.loaded_ids=[1,2,3]
        with self.assertRaisesRegex(RuntimeError,"EMPTY_PAYLOAD_MUTATION"):d.before_send(self.request(d))
    def test_loaded_controller_stage(self):
        d=self.fixture("B1_LOADED")
        d.ctl.can_start_leg=lambda _:False
        with self.assertRaisesRegex(RuntimeError,"ROUTE_TRANSFER_STAGE"):d.before_send(self.request(d))
    def test_wrong_request(self):
        d=self.fixture()
        req=self.request(d);req["request_id"]="other"
        with self.assertRaisesRegex(RuntimeError,"ROUTE_PRE_SEND_ID"):d.before_send(req)
    def test_actual_accepted_uuid(self):
        d=self.fixture()
        self.request(d)
        self.assertTrue(d.accepted("p3-test","TO_TABLE","a"*32))
        with self.assertRaises(RuntimeError):d.accepted("p3-test","TO_TABLE","b"*32)
    def test_failure_no_active(self):
        d=self.fixture()
        d.rt.step=lambda:None
        d.fail_closed()
        self.assertTrue(d.seq.failed and d.ctl.locked and d.nav.locked)
        d.rt.deferred_goal.clear.assert_called_once()
    def test_single_use(self):
        d=self.fixture()
        d.started=True
        with self.assertRaisesRegex(RuntimeError,"ROUTE_SINGLE_USE"):d.run()

if __name__=="__main__":unittest.main()
