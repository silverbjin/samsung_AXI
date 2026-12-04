import sys,unittest
from pathlib import Path
from types import SimpleNamespace as N
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"scripts"),str(ROOT/"src/smartdish_robot")]
from smartdish_mvp_odom_consumption import OdomConsumption
from smartdish_robot.product_stop_odom_ingress import OdomInbox
def msg(n,x=0.):return N(header=N(stamp=N(sec=0,nanosec=n)),pose=N(pose=N(position=N(x=x,y=0.))))
class OdomConsumptionTest(unittest.TestCase):
    def setUp(self):
        self.state=dict(odom=0,odom_first=None,odom_max=0.,times={})
        self.now=10.;self.c=OdomConsumption(self.state,lambda:self.now)
    def test_original_receive_and_all_consumed(self):
        q=OdomInbox();q.observe(msg(1),9.5);q.observe(msg(2,.1),9.9)
        seen=[];self.c.bind(lambda m,t:seen.append((m.header.stamp.nanosec,t)))
        for m,t in q.take():self.c.apply(m,t)
        self.assertEqual(seen,[(1,9.5),(2,9.9)])
        self.assertEqual(self.state["times"]["odom"],9.9)
        self.assertAlmostEqual(self.c.summary()["max_consume_delay_s"],.5)
        self.assertEqual(self.state["odom"],2);self.assertEqual(self.state["odom_max"],.1)
    def test_seed_without_restamp(self):
        self.c.apply(msg(1),8.)
        seen=[];self.c.bind(lambda m,t:seen.append(t))
        self.assertEqual(seen,[8.]);self.assertGreater(self.now-self.state["times"]["odom"],.3)
        with self.assertRaises(ValueError):self.c.bind(lambda m,t:None)
    def test_consumer_guard_exact_join(self):
        runtime=N(odom_n=0,odom_at=None,odom_xy=None)
        def receive(m,t):
            runtime.odom_n+=1;runtime.odom_at=t;runtime.odom_xy=(m.pose.pose.position.x,m.pose.pose.position.y)
        self.c.bind(receive);self.c.apply(msg(1,.1),9.8)
        stop=N(last_at=9.8,last_stamp=1);self.c.check_runtime(runtime,stop)
        self.assertEqual(self.c.summary()["guard_checks"],1)
        runtime.odom_at=10.
        with self.assertRaisesRegex(ValueError,"DRIFT"):self.c.check_runtime(runtime,stop)
    def test_bad_data_does_not_refresh(self):
        self.c.apply(msg(2),9.)
        for m,t in [(msg(2),9.1),(msg(1),9.1),(msg(3),8.9),(msg(3),10.1),(msg(3,float("nan")),9.1)]:
            with self.assertRaisesRegex(ValueError,"INVALID"):self.c.apply(m,t)
            self.assertEqual(self.state["times"]["odom"],9.)
if __name__=="__main__":unittest.main()
