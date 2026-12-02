import hashlib,io,json,sys,tarfile,tempfile,unittest,zipfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_g06_compact import compact,sha,OUTER,SCOPE
PIN="a"*40;RUN="123"
def j(d):return json.dumps(d).encode()
def tarbytes(files,*,bad=False,duplicate=False,unknown=False):
    buf=io.BytesIO();idx="".join(hashlib.sha256(v).hexdigest()+"  ./"+n+"\n" for n,v in files.items()).encode()
    if bad:idx=b"0"*64+b"  ./source_sha.txt\n"
    with tarfile.open(fileobj=buf,mode="w:gz") as t:
        rows=[*files.items(),("SHA256SUMS",idx)]
        if duplicate:rows.append(("source_sha.txt",files["source_sha.txt"]))
        if unknown:rows.append(("../escape",b"x"))
        for n,b in rows:
            i=tarfile.TarInfo("a04_live/"+n);i.size=len(b);t.addfile(i,io.BytesIO(b))
    return buf.getvalue()
class Compact(unittest.TestCase):
    def setUp(self):self.d=tempfile.TemporaryDirectory();self.root=Path(self.d.name);self.src=self.root/"src.zip";self.dst=self.root/"out.zip"
    def tearDown(self):self.d.cleanup()
    def fixture(self,**kw):
        fs={"source_sha.txt":(PIN+"\n").encode(),"session/evidence.json":j(dict(source_sha=PIN,run_id=RUN,ai_enabled=False,verdict="FAIL",first_error="fixture",perf_runtime_manifest={"profile_contract":dict(source_sha=PIN,run_id=RUN,ai_mode="OFF",profile="ACCEPT")})),"supervisor.json":j({"process_exit":1}),"private/unselected.bin":b"do not include"}
        tar=tarbytes(fs,**kw)
        with zipfile.ZipFile(self.src,"w") as z:
            z.writestr("a04-live.tar.gz",tar);z.writestr("a04-live.tar.gz.sha256",hashlib.sha256(tar).hexdigest()+"  a04-live.tar.gz\n")
    def native(self):return compact(self.src,self.dst,native=(PIN,RUN,"CI_OFF",1))
    def test_original(self):
        self.fixture();h=sha(self.src);r=self.native();self.assertEqual(r["scope"],SCOPE);self.assertFalse(r["acceptance"]);self.assertEqual(sha(self.src),h);self.assertEqual(r["archives"]["owner"]["internal_files"],4)
        with zipfile.ZipFile(self.dst) as z:self.assertFalse(any("unselected.bin" in n for n in z.namelist()))
        with self.assertRaises(ValueError):self.native()
    def test_index(self):
        self.fixture(bad=True)
        with self.assertRaisesRegex(ValueError,"INDEX"):self.native()
        self.assertFalse(self.dst.exists())
    def test_duplicate(self):
        self.fixture(duplicate=True)
        with self.assertRaisesRegex(ValueError,"TAR_MEMBER"):self.native()
    def test_traversal(self):
        self.fixture(unknown=True)
        with self.assertRaisesRegex(ValueError,"TAR_MEMBER"):self.native()
    def test_unknown_zip(self):
        self.fixture()
        with zipfile.ZipFile(self.src,"a") as z:z.writestr("secret",b"x")
        with self.assertRaisesRegex(ValueError,"NATIVE_SET"):self.native()
    def test_wrong_identity(self):
        self.fixture()
        with self.assertRaisesRegex(ValueError,"EVIDENCE_ID"):compact(self.src,self.dst,native=(PIN,"wrong","CI_OFF",1))
    def test_partial_owner_interrupted(self):
        b=b"interrupted";m=dict(schema=1,scope="DIAGNOSTIC_BUNDLE_NOT_ACCEPTANCE",source_sha=PIN,run_id=RUN,mode="off-test",exit_code=130,files={"console.log":dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())},missing=sorted(OUTER-{"console.log"}))
        with zipfile.ZipFile(self.src,"w") as z:z.writestr("DIAGNOSTIC_MANIFEST.json",j(m));z.writestr("console.log",b)
        r=compact(self.src,self.dst);self.assertEqual(r["diagnostic_status"],"PARTIAL");self.assertEqual(r["exit_code"],130);self.assertFalse(r["acceptance"])
    def test_partial_success_rejected(self):
        m=dict(schema=1,scope="DIAGNOSTIC_BUNDLE_NOT_ACCEPTANCE",source_sha=PIN,run_id=RUN,mode="off-test",exit_code=0,files={},missing=sorted(OUTER))
        with zipfile.ZipFile(self.src,"w") as z:z.writestr("DIAGNOSTIC_MANIFEST.json",j(m))
        with self.assertRaisesRegex(ValueError,"SUCCESS_PARTIAL"):compact(self.src,self.dst)
    def test_compact_not_input(self):
        self.fixture();self.native()
        with self.assertRaisesRegex(ValueError,"SOURCE_SCOPE|ZIP"):compact(self.dst,self.root/"other.zip")
if __name__=="__main__":unittest.main()
