import hashlib,json,tempfile,unittest,zipfile,sys,os,subprocess
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_e_g06_diagnostic import seal,paths,sha,relay_output,PIN,ORIGINAL_PIN
class T(unittest.TestCase):
 def test_success_exact_run_and_nested_originals(self):
    with tempfile.TemporaryDirectory() as t:
      p=Path(t);fs=paths(p,"run1")
      for k,v in fs.items():
        v.parent.mkdir(parents=True,exist_ok=True)
        if k.endswith(".tar.gz"):v.write_bytes(k.encode())
        elif k.endswith(".sha256"):v.write_text(sha(Path(str(v).removesuffix(".sha256")))+"  original\n")
        else:v.write_text("qa")
      dest=p/"one.zip";m=seal(dest,fs,"run1","off-test",0)
      self.assertTrue(all(m["original_archive_sidecar_match"].values()))
      with zipfile.ZipFile(dest) as z:
        self.assertEqual(set(z.namelist()),set(fs)|{"DIAGNOSTIC_MANIFEST.json"})
        self.assertEqual(z.testzip(),None)
 def test_failure_missing_qa_and_other_run_excluded(self):
    with tempfile.TemporaryDirectory() as t:
      p=Path(t);fs=paths(p,"run1");other=paths(p,"run2")["owner/a04-live.tar.gz"]
      other.parent.mkdir(parents=True);other.write_bytes(b"not same run")
      log=p/"console.log";log.write_text("SIGINT");fs["console.log"]=log
      m=seal(p/"one.zip",fs,"run1","off-test",130)
      self.assertEqual(set(m["files"]),{"console.log"});self.assertEqual(m["exit_code"],130)
      self.assertIn("owner/qa.tar.gz",m["missing"])
 def test_mismatch_preserved_not_pass(self):
    with tempfile.TemporaryDirectory() as t:
      p=Path(t);a=p/"a";b=p/"b";a.write_bytes(b"raw");b.write_text("0"*64+"  a\n")
      m=seal(p/"one.zip",{"owner/a04-live.tar.gz":a,"owner/a04-live.tar.gz.sha256":b},"run","off-test",3)
      self.assertIs(m["original_archive_sidecar_match"]["owner/a04-live.tar.gz"],False)
 def test_early_non_owner_failure_still_one_zip(self):
    with tempfile.TemporaryDirectory() as t:
      script=Path(__file__).resolve().parents[1]/"scripts/smartdish_e_g06_diagnostic.py"
      r=subprocess.run([sys.executable,str(script),"off-test"],env=os.environ|{"HOME":t},stdin=subprocess.DEVNULL,capture_output=True,text=True)
      self.assertEqual(r.returncode,2)
      files=list((Path(t)/"SmartDish_Diagnostics").glob("*.zip"))
      self.assertEqual(len(files),1);self.assertIn("SMARTDISH_DIAGNOSTIC_FILE=",r.stdout)
      with zipfile.ZipFile(files[0]) as z:
        m=json.loads(z.read("DIAGNOSTIC_MANIFEST.json"));self.assertEqual(m["exit_code"],2)
        self.assertIn("owner/qa.tar.gz",m["missing"]);self.assertIn("ACTUAL_WSL2_TTY_REQUIRED",z.read("console.log").decode())
 def test_partial_prompt_visible_before_child_input(self):
    import io,threading
    ready=threading.Event();log=io.StringIO()
    class Display(io.StringIO):
      def write(self,s):
        n=super().write(s)
        if "YES-E-OFF-TEST-GO 입력:" in self.getvalue():ready.set()
        return n
    display=Display()
    child=subprocess.Popen([sys.executable,"-u","-c","import sys;sys.stdout.write('YES-E-OFF-TEST-GO 입력:');sys.stdout.flush();print(input())"],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    thread=threading.Thread(target=relay_output,args=(child.stdout,log,display),daemon=True);thread.start()
    try:
      self.assertTrue(ready.wait(5),"partial prompt blocked waiting for newline")
      child.stdin.write(b"YES-E-OFF-TEST-GO\n");child.stdin.flush()
      self.assertEqual(child.wait(timeout=5),0);thread.join(5);self.assertFalse(thread.is_alive())
      self.assertEqual(log.getvalue(),display.getvalue())
      self.assertIn("YES-E-OFF-TEST-GO 입력:",log.getvalue())
    finally:
      if child.poll() is None:child.kill();child.wait()
      child.stdin.close();child.stdout.close();thread.join(5)
 def test_old_probe_and_new_owner_paths_distinct(self):
    p=Path("/tmp/fixture")
    self.assertIn(PIN, str(paths(p,"run")["owner/a04-live.tar.gz"]))
    self.assertIn(ORIGINAL_PIN,str(paths(p,"run",ORIGINAL_PIN)["owner/a04-live.tar.gz"]))
    self.assertNotEqual(PIN,ORIGINAL_PIN)
if __name__=="__main__":unittest.main()
