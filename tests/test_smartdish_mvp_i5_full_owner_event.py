import json,pathlib,sys,tempfile,threading,time,unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_mvp_i5_full_owner_event import event_wait
class Event(unittest.TestCase):
    def test_existing(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/"terminal.json";p.write_text('{"exit_code":1}')
            self.assertEqual(event_wait(p,1),({"exit_code":1},"ALREADY_TERMINAL_RECOVERY"))
    def test_close(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/"terminal.json"
            def write():
                time.sleep(.1);p.write_text('{"exit_code":0}')
            t=threading.Thread(target=write);t.start()
            self.assertEqual(event_wait(p,2),({"exit_code":0},"INOTIFY_TERMINAL_CLOSE"));t.join()
    def test_timeout(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(TimeoutError):event_wait(pathlib.Path(d)/"terminal.json",.05)
if __name__=="__main__":unittest.main()
