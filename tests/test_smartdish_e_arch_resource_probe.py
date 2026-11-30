import json,os,sys,tempfile,time,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_e_arch_resource_probe import proc_stat,subtree,snapshot,ResourceProbe
class TestResource(unittest.TestCase):
    def test_actual_read_only_proc(self):
        p=proc_stat(os.getpid())
        self.assertEqual(p["pid"],os.getpid());self.assertEqual(p["ppid"],os.getppid())
        r=snapshot(os.getpid());self.assertIn(os.getpid(),[p["pid"] for p in r["processes"]]);self.assertGreater(r["clock_ticks_per_s"],0)
        self.assertGreaterEqual(r["end_ns"],r["steady_ns"])
    def test_receipt(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);r=ResourceProbe(p,"a"*40,"test")
            end=time.monotonic()+2.
            while r.rows==0 and not r.error and time.monotonic()<end:time.sleep(.01)
            q=r.close();self.assertTrue(q["stopped"]);self.assertIsNone(q["error"]);self.assertGreater(q["samples"],0)
            rows=[json.loads(x) for x in (p/"resource_samples.jsonl").read_text().splitlines()]
            self.assertEqual(len(rows),q["samples"]);self.assertEqual(rows[0]["source_sha"],"a"*40)
    def test_stat_parser_parenthesis(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"42";p.mkdir()
            f=["S","7"]+["0"]*20;f[11]="12";f[12]="13";f[19]="999";f[21]="8"
            (p/"stat").write_text("42 (a b) c) "+" ".join(f)+"\n")
            r=proc_stat(42,p.parent)
            self.assertEqual((r["comm"],r["ppid"],r["user_ticks"],r["system_ticks"],r["start_ticks"],r["rss_pages"]),("a b) c",7,12,13,999,8))
if __name__=="__main__":unittest.main()
