"""No ROS needed: original callback clocks and unchanged STOP safety."""
import sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src/smartdish_robot"))
from smartdish_robot.product_stop_odom_ingress import OdomInbox,OdomBoundaryTrace,check_stop_ingress_fault
from smartdish_robot.product_contract import StopMonitor,ContractError

class TestStopOdomIngress(unittest.TestCase):
    def test_boundary_preserves_take_and_unsupported_sequence(self):
        q=OdomBoundaryTrace(stride=2,limit=1)
        q.taken(100,110);q.callback({"publication_sequence_number":7,"reception_sequence_number":None},120)
        q.taken(130,140);q.callback({"publication_sequence_number":8,"reception_sequence_number":2**64-1},155)
        q.lost();s=q.summary()
        self.assertEqual(s["takes"],2);self.assertEqual(s["callbacks"],2)
        self.assertEqual(s["max_take_to_callback_ns"],15);self.assertEqual(s["unmatched"],0)
        self.assertEqual(s["sample_overwritten"],1);self.assertIsNone(s["last"]["reception_sequence_number"])
        self.assertEqual(s["first_loss"]["last_callback"]["publication_sequence_number"],8)

    def test_fault_propagates_to_existing_session_exception(self):
        from types import SimpleNamespace
        check_stop_ingress_fault(SimpleNamespace(odom_ingress=None,callback_error="unrelated"))
        check_stop_ingress_fault(SimpleNamespace(odom_ingress=object(),callback_error=None))
        with self.assertRaisesRegex(RuntimeError,"E_STOP_INGRESS_LATCHED:MVP_STOP_ODOM_DDS_LOSS"):
            check_stop_ingress_fault(SimpleNamespace(odom_ingress=object(),callback_error="MVP_STOP_ODOM_DDS_LOSS"))

    def test_original_receipt_fifo(self):
        q=OdomInbox(4)
        for i in range(4):q.observe(i,10.+i*.02)
        self.assertEqual(q.take(),tuple((i,10.+i*.02) for i in range(4)))
        self.assertEqual(q.take(),())
        self.assertEqual(q.summary()["drained"],4)
    def test_overflow_latches(self):
        q=OdomInbox(1);q.observe(1,1.);q.observe(2,1.02)
        with self.assertRaisesRegex(RuntimeError,"OVERFLOW"):q.take()
        self.assertEqual(q.summary()["pending"],1)
    def test_loss_and_worker_failure_latch(self):
        q=OdomInbox();q.report_loss(1);q.fault("SECOND")
        with self.assertRaisesRegex(RuntimeError,"DDS_LOSS"):q.take()
        self.assertEqual(q.summary()["reported_lost"],1)
    def test_loss_timestamp_and_post_fault_rejection_are_distinct(self):
        q=OdomInbox(4)
        q.observe(1,1.0)
        self.assertEqual(q.take(),((1,1.0),))
        q.observe(2,1.25)
        q.report_loss(4,total_count=4,steady_ns=1500000000)
        q.observe(3,1.75);q.observe(4,2.0)
        q.report_loss(2,total_count=6,steady_ns=2100000000)
        with self.assertRaisesRegex(RuntimeError,"DDS_LOSS"):q.take()
        s=q.summary()
        self.assertEqual(s["reported_lost"],6)
        self.assertEqual(s["discarded_after_fault"],2)
        self.assertEqual(s["loss_event_count"],2)
        self.assertEqual(s["overflow_rejected"],0)
        self.assertTrue(s["callback_accounting_exact"])
        self.assertEqual(s["first_loss_event"],dict(steady_ns=1500000000,total_count=4,
            total_count_change=4,received=2,drained=1,pending=1,previous_error=None,
            last_receive_steady_ns=1250000000))

    def test_overflow_and_later_rejection_are_distinct(self):
        q=OdomInbox(1);q.observe(1,1.0);q.observe(2,1.25);q.observe(3,1.5)
        s=q.summary()
        self.assertEqual(s["reported_lost"],0)
        self.assertEqual(s["overflow_rejected"],1)
        self.assertEqual(s["discarded_after_fault"],1)
        self.assertTrue(s["callback_accounting_exact"])
        with self.assertRaisesRegex(RuntimeError,"OVERFLOW"):q.take()

    def test_original_stop_replay_boundary(self):
        # Synthetic zero-velocity fixture using the observed callback times,
        # NOT a claim that independent metadata includes actual velocities.
        q=OdomInbox();m=StopMonitor(dwell_s=1.3)
        for i in range(15):m.observe(i+1,474.2+i*.1,0.,0.)
        m.observe(16,475.680354646,0.,0.)
        self.assertFalse(m.verified(475.980937810))
        for i,t in enumerate((475.584325865,475.642639270,475.677765203,
                              475.715460509,475.760233494,475.793948937)):
            q.observe(17+i,t)
        # Earlier fixture times are not restamped; a genuine reversed receive
        # cannot be injected into the already advanced original monitor.
        stamp,at=q.take()[0]
        with self.assertRaises(ContractError):m.observe(stamp,at,0.,0.)
        m=StopMonitor(dwell_s=1.3);q=OdomInbox()
        for i in range(15):m.observe(i+1,474.1+i*.1,0.,0.)
        for i,t in enumerate((475.553322131,475.584325865,475.642639270,
                              475.677765203,475.715460509,475.760233494,475.793948937)):
            q.observe(i+16,t)
        for stamp,at in q.take():m.observe(stamp,at,0.,0.)
        self.assertTrue(m.verified(475.980937810))
        self.assertFalse(m.verified(476.094))
    def test_real_gap_and_motion_reset(self):
        m=StopMonitor(dwell_s=1.3)
        for i in range(15):m.observe(i+1,1.+i*.1,0.,0.)
        self.assertTrue(m.verified(m.last_at))
        m.observe(16,2.71,0.,0.);self.assertFalse(m.verified(2.71))
        m.observe(17,2.72,.03,0.);self.assertFalse(m.verified(2.72))
    def test_no_restamp_on_late_drain(self):
        q=OdomInbox();q.observe(1,1.0);m=StopMonitor()
        for stamp,at in q.take():m.observe(stamp,at,0.,0.)
        self.assertFalse(m.verified(1.301))
if __name__=="__main__":unittest.main()
