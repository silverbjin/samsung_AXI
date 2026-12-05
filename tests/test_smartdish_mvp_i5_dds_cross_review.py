import sys,unittest,tempfile,pathlib,copy
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_mvp_i5_dds_cross_review import key,compare_rows,SpoolParts,repeat_decision,CHECKS
class Tests(unittest.TestCase):
    def test_multiset_exact_and_mismatch(self):
        a=key(1,"odom","base",(0,0,0),(0,0,0),(1,0,0),(0,0,0,1));b=key(2,"odom","base",(0,0,0),(0,0,0),(2,0,0),(0,0,0,1))
        self.assertTrue(compare_rows([a,b],[b,a])["exact"])
        self.assertEqual(compare_rows([a,a,b],[a,b])["native_only"],1)
        self.assertEqual(compare_rows([a,b],[a])["common"],1)
    def test_spool_boundaries(self):
        with tempfile.TemporaryDirectory() as d:
            a=pathlib.Path(d)/"a";b=pathlib.Path(d)/"b";a.write_bytes(b"abc");b.write_bytes(b"def")
            with SpoolParts([a,b]) as f:
                self.assertEqual(f.read(4),b"abcd");self.assertEqual(f.read(3),b"ef");self.assertEqual(f.read(1),b"");self.assertEqual(f.total,6)
    def pair(self,run):
        x=dict(scope="D03_ACTUAL_DDS_CROSS_RECEIVER_REVIEW",decision="ONE_RUN_DDS_SCOPE_PASS_PENDING_REPEAT",checks={k:True for k in CHECKS},source_sha=run,run_id=run,archive_sha256=run,first_error=None,stop_odom={"requested_reliability":"RELIABLE"},consumption={"max_guard_age_s":.1,"guard_checks":1},publisher_denominator="NOT_MEASURED")
        t=dict(source_sha=run,run_id=run,archive_sha256=run,first_error=None,review="PASS_DIAGNOSTIC_PHASE_JOIN",terminal={"exit_code":0},bullet_comparison={"contact":{"TO_RETURN":{"samples":10,"support_connected_samples":10}},"strict_physics":{"strict_result":{"pass":True}}})
        return x,t
    def test_repeat_pass_and_reject_duplicate(self):
        a,b=self.pair("1");c,d=self.pair("2")
        self.assertEqual(repeat_decision(a,b,c,d)["decision"],"MITIGATION_VALIDATED")
        self.assertEqual(repeat_decision(a,b,a,b)["decision"],"HOLD")
        c["checks"]["cross_receiver_exact"]=False
        self.assertEqual(repeat_decision(a,b,c,d)["decision"],"HOLD")
    def test_repeat_reject_physical_failure(self):
        a,b=self.pair("1");c,d=self.pair("2");d["bullet_comparison"]["strict_physics"]["strict_result"]["pass"]=False
        self.assertEqual(repeat_decision(a,b,c,d)["decision"],"HOLD")
