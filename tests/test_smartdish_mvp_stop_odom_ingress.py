"""No ROS needed: original callback clocks and unchanged STOP safety."""
import sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src/smartdish_robot"))
from smartdish_robot.product_stop_odom_ingress import OdomInbox
from smartdish_robot.product_contract import StopMonitor,ContractError

class TestStopOdomIngress(unittest.TestCase):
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
