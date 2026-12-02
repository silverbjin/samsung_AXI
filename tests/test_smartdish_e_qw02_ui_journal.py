import json,sys,tempfile,unittest,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_e_qw02_ui_journal import UiJournal
class Tests(unittest.TestCase):
    def test_parity_and_flush_before_return(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);times=iter((1.,2.,3.));j=UiJournal(p,lambda:next(times))
            rows=[("request",{"request_id":"r"}),("status",{"state":"TO_TABLE"}),("status",{"state":"COMPLETED"})]
            for i,(event,body) in enumerate(rows):
                j.record(event,body)
                self.assertEqual(len((p/"ui_events.jsonl").read_text().splitlines()),i+1)
            j.close()
            expected=[dict(event=k,steady_s=float(i+1),body=v) for i,(k,v) in enumerate(rows)]
            self.assertEqual(json.loads((p/"ui_events.json").read_text()),expected)
            self.assertEqual([json.loads(l) for l in (p/"ui_events.jsonl").read_text().splitlines()],expected)
    def test_invalid_record_no_publishable_return(self):
        with tempfile.TemporaryDirectory() as t:
            j=UiJournal(t)
            with self.assertRaises(ValueError):j.record("status",{"bad":float("nan")})
            self.assertEqual(j.events,[])
            j.close()
    def test_no_overwrite(self):
        with tempfile.TemporaryDirectory() as t:
            j=UiJournal(t);j.close()
            with self.assertRaises(FileExistsError):UiJournal(t)
    def test_synthetic_io_cost(self):
        rows=[dict(event="status",steady_s=float(i),body=dict(state="TO_TABLE",request_id="r",remaining_s=i)) for i in range(1000)]
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);a=[];start=time.perf_counter()
            for r in rows:
                a.append(r);(p/"legacy.json").write_text(json.dumps(a,indent=2)+"\n")
            old=time.perf_counter()-start
            times=iter(float(i) for i in range(len(rows)));start=time.perf_counter();j=UiJournal(p,lambda:next(times))
            for r in rows:j.record(r["event"],r["body"])
            j.close();new=time.perf_counter()-start
            self.assertEqual(json.loads((p/"legacy.json").read_text()),json.loads((p/"ui_events.json").read_text()))
            print("UI_JOURNAL_SYNTHETIC seconds_legacy=",old,"seconds_candidate=",new,"events=",len(rows),flush=True)
if __name__=="__main__":unittest.main()
