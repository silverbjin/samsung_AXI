import sys,unittest,os
from pathlib import Path
from types import SimpleNamespace as NS
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_e_perf_probe import Counter,Collector,ProbeChild,ns,thread_delta,thread_snapshot
import tempfile,json
class Tests(unittest.TestCase):
    def test_count(self):
        c=Counter()
        for i in range(3):c.add(i*1000000,i*2000000)
        self.assertEqual(c.result()["observed_sim_hz"],1000)
        self.assertEqual(c.result()["observed_wall_hz"],500)
    def test_reset(self):
        c=Counter()
        for x in (2,2,1):c.add(x,x)
        self.assertIsNone(c.result()["observed_sim_hz"])
        self.assertEqual(c.result()["reversed"],1)
    def test_empty(self):
        self.assertIsNone(Counter().result()["observed_wall_hz"])
    def test_stamp(self):
        self.assertEqual(ns(NS(sec=1,nsec=2)),1000000002)
        with self.assertRaises(ValueError):ns(NS(sec=1,nsec=1000000000))
    def test_scope(self):
        with self.assertRaises(ValueError):Collector("bad/world",[])
        with self.assertRaises(ValueError):Collector("restaurant",["/cmd_vel"])
    def test_pid_reuse(self):
        r=dict(pid=1,pid_start_ticks=2,tid=1,tid_start_ticks=3,comm="x",cpu_ticks=10)
        a=dict(rows=[r],ticks_per_s=100)
        b=dict(rows=[dict(r,cpu_ticks=110),dict(r,tid_start_ticks=4,cpu_ticks=1000)],ticks_per_s=100)
        self.assertEqual(len(thread_delta(a,b,1000000000)),1)
        self.assertEqual(thread_delta(a,b,1000000000)[0]["cpu_percent"],100)
    def test_proc_actual(self):
        t=thread_snapshot(os.getpid())
        self.assertTrue(any(r["pid"]==os.getpid() for r in t["rows"]))
        self.assertFalse(t["truncated"])
    def test_missing_child_holds(self):
        with tempfile.TemporaryDirectory() as d:
            p=ProbeChild(d,"a"*40,"fixture","perf_fixture",[])
            self.assertEqual(p.close()["status"],"PERF_DIAGNOSTIC_HOLD")
            self.assertEqual(json.loads((Path(d)/"perf_native_receipt.json").read_text())["motion_authorization"],"NONE")
    def test_child_bad_scope(self):
        with self.assertRaises(ValueError):ProbeChild("/tmp","bad","fixture","perf_fixture",[])
if __name__=="__main__":unittest.main()
