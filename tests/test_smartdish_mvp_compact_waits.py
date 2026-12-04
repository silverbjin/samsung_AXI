import json,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_e_product_pose_diagnostics import PoseDiagnostics
from smartdish_mvp_ecm_screen import compact_requested,COMPACT_FLAG
class CompactWaitsTest(unittest.TestCase):
    def test_admission(self):
        self.assertFalse(compact_requested({},ecm_screen=False))
        self.assertTrue(compact_requested({COMPACT_FLAG:"1"},ecm_screen=True))
        for env,screen in (({COMPACT_FLAG:"1"},False),({COMPACT_FLAG:"0"},True)):
            with self.assertRaisesRegex(ValueError,"COMPACT_SCOPE"):compact_requested(env,ecm_screen=screen)
    def test_exact_adopted_fault_and_raw_preserved(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);d=PoseDiagnostics(p,{"source_sha":"a"*40},compact_waits=True)
            v={"name":"waffle_pi","sim_ns":100,"xyz":[0,0,0],"q":[0,0,0,1]}
            d.receive(v,"e-product_TO_RETURN",True)
            ctx={"robot":v,"phase":"e-product_TO_RETURN"}
            d.decision("TF_WAIT",ctx);d.decision("DISH_QUEUE_WAIT",ctx);d.decision("SAMPLE_WRITTEN",ctx)
            d.fault("FAULT_TEST",ctx);d.close()
            rows=[json.loads(x) for x in (p/"pose_sample_decisions.jsonl").read_text().splitlines()]
            self.assertEqual([x["decision"] for x in rows],["SAMPLE_WRITTEN","FAULT"])
            self.assertEqual(rows[0]["context"],ctx)
            self.assertEqual(len((p/"pose_dds_received.jsonl").read_text().splitlines()),1)
            self.assertEqual(json.loads((p/"first-fault.json").read_text())["reason"],"FAULT_TEST")
            self.assertEqual(json.loads((p/"pose_diagnostics_summary.json").read_text())["compact_wait_counts"],{"TF_WAIT":1,"DISH_QUEUE_WAIT":1})
    def test_default_retains_wait(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);d=PoseDiagnostics(p,{});d.decision("TF_WAIT",{});d.close()
            self.assertEqual(json.loads((p/"pose_sample_decisions.jsonl").read_text())["decision"],"TF_WAIT")
            self.assertNotIn("compact_wait_counts",json.loads((p/"pose_diagnostics_summary.json").read_text()))
if __name__=="__main__":unittest.main()
