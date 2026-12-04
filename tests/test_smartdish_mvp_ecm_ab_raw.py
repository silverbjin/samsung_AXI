import hashlib,io,sys,tarfile,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_mvp_ecm_ab_raw import intake
def make(root,*,tamper=False,extra=False):
    raw=b"small evidence\n";digest=hashlib.sha256(raw).hexdigest()
    files={"a04_live/source_sha.txt":raw,"a04_live/raw.spool":b"x"*500}
    index=digest+"  ./source_sha.txt\n"+hashlib.sha256(files["a04_live/raw.spool"]).hexdigest()+"  ./raw.spool\n"
    if tamper:files["a04_live/source_sha.txt"]+=b"tampered"
    if extra:files["a04_live/unindexed"]=b"x"
    files["a04_live/SHA256SUMS"]=index.encode()
    tar=root/"archive.tar.gz";side=root/"archive.sha256"
    with tarfile.open(tar,"w:gz") as t:
        for n,v in files.items():
            m=tarfile.TarInfo(n);m.size=len(v);t.addfile(m,io.BytesIO(v))
    side.write_text(hashlib.sha256(tar.read_bytes()).hexdigest()+"  archive.tar.gz\n")
    dst=root/"out";dst.mkdir();return tar,side,dst
class RawIntake(unittest.TestCase):
    def test_hash_all_extract_selected(self):
        with tempfile.TemporaryDirectory() as d:
            tar,side,dst=make(Path(d));root,i=intake(tar,side,dst)
            self.assertEqual(i["internal_files"],2);self.assertTrue(i["archive_index_verified"])
            self.assertTrue((root/"source_sha.txt").is_file());self.assertFalse((root/"raw.spool").exists())
    def test_tamper(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaisesRegex(ValueError,"INDEX_MISMATCH"):intake(*make(Path(d),tamper=True))
    def test_unindexed_member(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaisesRegex(ValueError,"INDEX_MISMATCH"):intake(*make(Path(d),extra=True))
    def test_sidecar_mismatch(self):
        with tempfile.TemporaryDirectory() as d:
            tar,side,dst=make(Path(d));side.write_text("0"*64)
            with self.assertRaisesRegex(ValueError,"TAR_SHA"):intake(tar,side,dst)
if __name__=="__main__":unittest.main()
