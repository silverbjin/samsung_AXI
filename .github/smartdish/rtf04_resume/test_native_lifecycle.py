import json,sys,tempfile,time,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_e_arch_session_shadow import manifest
from smartdish_e_rtf80_spool import MAGIC,encode,sha
from smartdish_e_rtf80_native_lifecycle import NativeChild
PIN="a"*40;RUN="fixture"
# This independent real subprocess only models the native protocol, not DDS.
CHILD=r'''
import json,signal,sys,time
from pathlib import Path
sys.path.insert(0,sys.argv[5])
from smartdish_e_rtf80_spool import MAGIC,encode,sha
root=Path(sys.argv[1]);rows=json.loads(sys.argv[2]);mode=sys.argv[3];pin=sys.argv[4]
stop=False
def sig(*_):
    global stop
    if mode!="ignore":stop=True
signal.signal(signal.SIGINT,sig)
if mode=="early":sys.exit(3)
if mode!="timeout":
    tmp=root/"ready.tmp"
    tmp.write_text(json.dumps(dict(scope="OWNER_NATIVE_RAW_SPOOL_CANDIDATE",source_sha="b"*40 if mode=="bad" else pin,run_id="fixture",topics=sorted(x["topic"] for x in rows),motion_authorization="NONE")))
    tmp.rename(root/"ready.json")
while not stop:time.sleep(.01)
required=[x for x in rows if x["required"]]
p=root/"raw.spool"
p.write_bytes(MAGIC+b"".join(encode(i+1,x["topic"],x["type"],b"\x00\x01\x00\x00abc",100+i) for i,x in enumerate(required)))
(root/"native_receipt.json").write_text(json.dumps(dict(scope="OWNER_NATIVE_RAW_SPOOL_CANDIDATE",source_sha=pin,run_id="fixture",motion_authorization="NONE",complete=True,writer_stopped=True,dropped=0,written=len(required),received=len(required),queue_high_water=1,spool_sha256=sha(p))))
'''
class Lifecycle(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)/"raw";self.rows=manifest({"/smartdish/a04/contact/c%03d"%i:{} for i in range(28)},False)
    def tearDown(self):self.tmp.cleanup()
    def child(self,mode="ok",start=2.,stop=.3):
        return NativeChild(self.root,self.rows,PIN,RUN,[sys.executable,"-c",CHILD,str(self.root),json.dumps(self.rows),mode,PIN,str(Path(__file__).resolve().parents[1]/"scripts")],startup_timeout=start,shutdown_timeout=stop)
    def test_clean(self):
        c=self.child();c.start();r=c.close();self.assertEqual(r["recorder_integrity"],"COMPLETE");self.assertTrue(c.signalled);self.assertFalse(c.forced)
        with self.assertRaisesRegex(RuntimeError,"ALREADY_CLOSED"):c.close()
    def test_bad_ready(self):
        c=self.child("bad")
        with self.assertRaisesRegex(RuntimeError,"READY_ID"):c.start()
        self.assertIsNotNone(c.proc.poll());self.assertFalse((self.root/"receipt.json").exists())
    def test_early(self):
        c=self.child("early")
        with self.assertRaisesRegex(RuntimeError,"EARLY_EXIT"):c.start()
        self.assertFalse((self.root/"receipt.json").exists())
    def test_timeout(self):
        c=self.child("timeout",start=.3)
        with self.assertRaisesRegex(RuntimeError,"READY_TIMEOUT"):c.start()
        self.assertIsNotNone(c.proc.poll())
    def test_forced(self):
        c=self.child("ignore");c.start()
        with self.assertRaisesRegex(ValueError,"NATIVE_CHILD_EXIT"):c.close()
        self.assertTrue(c.forced);self.assertFalse((self.root/"receipt.json").exists())
    def test_wrong_manifest(self):
        with self.assertRaises(ValueError):NativeChild(self.root,[],PIN,RUN,[sys.executable])
if __name__=="__main__":unittest.main()
