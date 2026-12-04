import sys,unittest,hashlib,json,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_mvp_i3_settle_review import verify,sha,SOURCE,RUN,ARCHIVE,BINARY
D=hashlib.sha256(b"payload").hexdigest()
OD=hashlib.sha256(bytes.fromhex(D)).hexdigest()
PIN="3883423cf6061407a39b79aab525b16a0e1c1cf5"
NEW="f9d81fae1570bae2bad61784aa020a9e934df2a71eebc5e1592b55eeda8dfe25"
CLAIM="MVP_I3_DEPTH16_TABLE_3883423_306023"
class DepthReviewTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name);self.leg=self.root/"TO_TABLE";self.leg.mkdir()
        self.manifest=dict(source_sha=SOURCE,run_id=RUN,archive_sha256=ARCHIVE,windows={"TO_TABLE":{"topics":{"/clock":{"count":1,"ordered_payload_digest":OD}}}})
        self.terminal=dict(source_sha=PIN,claim_id=CLAIM,scope="ISOLATED_DDS_STARTUP_SETTLE_ONLY",leg="TO_TABLE",exit_code=0,binary_sha256=NEW,diagnostic_depth=16,product_acceptance=False,motion_authorization="NONE")
        native=dict(status="COMPLETE",received=1,committed=1,qos_events=0)
        self.write("native.json",native);self.write("pump_receipt.json",dict(error=None,high_water_chunks=1,capacity_chunks=8))
        self.write("trace.tsv",f"S\t/clock\t0\t1\t2\t3\t{D}\nR\t/clock\t4\t{D}\n")
        self.write("native.log","MVP_I3_DIAGNOSTIC_DEPTH=16\n")
        self.write("result.json",dict(scope="MVP_I3_ISOLATED_DDS_TRANSPORT_ONLY",product_acceptance=False,motion_authorization="NONE",transport_pass=True,errors=[],faults=[],source_records=1,startup_settle_enabled=True,startup_settle_elapsed_s=.25,native=native,pump_high_water=1,sent={"/clock":1},received={"/clock":dict(count=1,ordered_payload_digest=OD,exact=True)},trace_sha256=self.terminal["trace.tsv_sha256"]))
    def write(self,name,value):
        p=self.leg/name;p.write_text(value if isinstance(value,str) else json.dumps(value));self.terminal[name+"_sha256"]=sha(p)
    def run_review(self,**kwargs):
        p=self.root/"terminal.json";p.write_text(json.dumps(self.terminal))
        return verify(self.root,self.manifest,"TO_TABLE",PIN,CLAIM,sha(p),**kwargs)
    def test_valid(self):
        r=self.run_review(binary_sha=NEW,diagnostic_depth=16)
        self.assertTrue(r["zero_loss"]);self.assertFalse(r["product_acceptance"]);self.assertEqual(r["diagnostic_depth"],16)
    def test_log_missing_marker(self):
        self.write("native.log","other\n")
        with self.assertRaisesRegex(ValueError,"DEPTH_LOG"):self.run_review(binary_sha=NEW,diagnostic_depth=16)
    def test_log_tamper(self):
        (self.leg/"native.log").write_text("changed")
        with self.assertRaisesRegex(ValueError,"DEPTH_LOG_HASH"):self.run_review(binary_sha=NEW,diagnostic_depth=16)
    def test_wrong_binary(self):
        with self.assertRaisesRegex(ValueError,"TERMINAL"):self.run_review(binary_sha=BINARY,diagnostic_depth=16)
    def test_wrong_scope(self):
        self.terminal["motion_authorization"]="LIVE"
        with self.assertRaisesRegex(ValueError,"TERMINAL"):self.run_review(binary_sha=NEW,diagnostic_depth=16)
    def test_no_depth_proof(self):
        self.terminal.pop("diagnostic_depth")
        with self.assertRaisesRegex(ValueError,"DIAGNOSTIC_DEPTH"):self.run_review(binary_sha=NEW,diagnostic_depth=16)
if __name__=="__main__":unittest.main()
