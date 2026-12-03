import sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import smartdish_qw_to_return_p3_review as p
class Reviewer(unittest.TestCase):
    def ecm(self,tail,terminal="POST_MISSION_SHUTDOWN_RED_DIAGNOSTIC_ONLY"):
        with tempfile.TemporaryDirectory() as d:
            a=Path(d)/"a";b=Path(d)/"b"
            a.write_bytes(b"\t".join([b"h"]*38)+b"\n"+b"1000000\t"+b"\t".join([b"0"]*37)+b"\n"+tail)
            return p.ecm_copy(a,b,1000000,terminal)
    def test_tail(self):
        self.assertEqual(self.ecm(b"2000000\t2")["excluded_post_route_tail"][0]["fields"],2)
    def test_tail_in_window(self):
        with self.assertRaisesRegex(ValueError,"ECM_MALFORMED_SCOPE"):self.ecm(b"1000000\t2")
    def test_tail_clean(self):
        with self.assertRaisesRegex(ValueError,"ECM_MALFORMED_SCOPE"):self.ecm(b"2000000\t2","CLEAN_DIAGNOSTIC")
    def test_tail_mid_file(self):
        with self.assertRaisesRegex(ValueError,"ECM_MALFORMED_NOT_TAIL"):self.ecm(b"2000000\t2\n3000000\t"+b"\t".join([b"0"]*37)+b"\n")
    def rows(self):
        return [dict(steady_ns=i*100000000,duplicate=False,linear=[0,0,0],angular=[0,0,0]) for i in range(101)]
    def test_wait(self):
        self.assertEqual(p.wait_replay(self.rows(),0,10000000000,10),101)
    def test_wait_gap(self):
        a=self.rows();del a[30:35]
        with self.assertRaisesRegex(ValueError,"WAIT_RAW_STOP"):p.wait_replay(a,0,10000000000,10)
    def test_wait_motion(self):
        a=self.rows();a[55]["linear"]=[.1,0,0]
        with self.assertRaisesRegex(ValueError,"WAIT_RAW_STOP"):p.wait_replay(a,0,10000000000,10)
    def test_terminal_unrelated(self):
        e=dict(moving=dict(route_complete=True,nav_quiescent=True),quiescence=dict(paused=True,clock_quiescent=True),cleanup=dict(exit=0,forced=False),
           lifecycle_shutdown=dict(a="ACK",b="ACK",c="ACK"),launch_writer_shutdown=dict(all_writers_exited=True),verdict="FAIL",
           first_error="Other error",launch_child_review=dict(pass_=False,faults=[]))
        c=dict(clean=True,remaining=[],forced_pids=[]);sup=dict(reason=None,cleanup=c,process_exit=1)
        with self.assertRaisesRegex(ValueError,"UNRELATED_RED"):p.terminal_scope(e,sup,c)
    def test_known_terminal_red(self):
        e=dict(moving=dict(route_complete=True,nav_quiescent=True),quiescence=dict(paused=True,clock_quiescent=True),cleanup=dict(exit=0,forced=False),
           lifecycle_shutdown=dict(a="ACK",b="ACK",c="ACK"),launch_writer_shutdown=dict(all_writers_exited=True),verdict="FAIL",
           first_error="RuntimeError('P3_SHUTDOWN_RED')",launch_child_review={"pass":False,"faults":[p.FAULT]})
        c=dict(clean=True,remaining=[],forced_pids=[]);sup=dict(reason=None,cleanup=c,process_exit=1)
        self.assertEqual(p.terminal_scope(e,sup,c),"POST_MISSION_SHUTDOWN_RED_DIAGNOSTIC_ONLY")
        c["remaining"]=[12]
        with self.assertRaisesRegex(ValueError,"RESIDUAL"):p.terminal_scope(e,sup,c)
if __name__=="__main__":unittest.main()
