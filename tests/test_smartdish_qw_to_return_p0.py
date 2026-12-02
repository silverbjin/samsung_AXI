import importlib.util
import io
from pathlib import Path
import unittest

spec=importlib.util.spec_from_file_location("p0",Path(__file__).parents[1]/"scripts/smartdish_qw_to_return_p0.py")
p0=importlib.util.module_from_spec(spec)
spec.loader.exec_module(p0)

class TestP0(unittest.TestCase):
    def test_truncated_ecm_is_recorded(self):
        h=b"sim_ns\ti\tdt\tcomponents\tpair_count\tpairs\tid\tx\ty\n"
        rows,invalid=p0.parse_ticks(io.BytesIO(h+b"1\t1\t1\t2\t1\t1:2\t1\t0\t0\n2\t2\n"))
        self.assertEqual(len(rows),1)
        self.assertEqual(invalid,[{"line":3,"fields":2,"expected_fields":9,"sim_ns":2}])
    def test_nonmonotonic_rejected(self):
        h=b"sim_ns\ti\tdt\tcomponents\tpair_count\tpairs\tid\tx\ty\n"
        row=b"1\t1\t1\t2\t1\t1:2\t1\t0\t0\n"
        with self.assertRaises(ValueError):
            p0.parse_ticks(io.BytesIO(h+row+row))
    def test_cpu_missing(self):
        self.assertEqual(p0.cpu_interval([],0,1,1,100)["status"],"UNKNOWN_INSUFFICIENT_SAMPLES")
    def test_cpu_pid_reuse_not_counted(self):
        def sample(t,start,ticks):
            return {"steady_ns":t,"end_ns":t,"processes":[{"pid":1,"start_ticks":start,"comm":"ruby","user_ticks":ticks,"system_ticks":0}]}
        r=p0.cpu_interval([sample(0,1,10),sample(1000000000,2,20)],0,1000000000,1,100)
        self.assertEqual(r["cpu_s"],0)
        self.assertEqual(r["unmatched_process_intervals"],1)
if __name__=="__main__":
    unittest.main()
