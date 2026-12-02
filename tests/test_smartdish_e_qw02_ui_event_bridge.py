import ast,select,sys,threading,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from smartdish_e_qw02_ui_event_bridge import EventMailbox,render_key
class Tests(unittest.TestCase):
    def test_event_wakeup_order_and_batch(self):
        m=EventMailbox(batch=2);seen=[]
        try:
            t=threading.Thread(target=lambda:[m.post(i) for i in range(5)]);t.start();t.join()
            for _ in range(3):
                self.assertTrue(select.select([m.rx],[],[],1)[0]);m.drain(seen.append)
            self.assertEqual(seen,list(range(5)));self.assertEqual(m.posted,m.delivered)
            self.assertFalse(select.select([m.rx],[],[],0)[0])
        finally:m.close()
    def test_overflow_fail_closed(self):
        m=EventMailbox(capacity=1)
        try:
            m.post(1)
            with self.assertRaisesRegex(RuntimeError,"OVERFLOW"):m.post(2)
            with self.assertRaisesRegex(RuntimeError,"OVERFLOW"):m.drain(lambda x:None)
        finally:m.close()
    def test_worker_fault(self):
        m=EventMailbox()
        try:
            m.fail("ROS_FAIL");self.assertTrue(select.select([m.rx],[],[],1)[0])
            with self.assertRaisesRegex(RuntimeError,"ROS_FAIL"):m.drain(lambda x:None)
        finally:m.close()
    def test_render_key(self):
        d=dict(state="TO_TABLE",remaining_s=2,request_id="r")
        self.assertEqual(render_key(d),render_key(d|{"unused":5}))
        for k,v in (("state","SAFE_HOLD"),("remaining_s",1),("request_id","q"),("action_allowed",True)):
            self.assertNotEqual(render_key(d),render_key(d|{k:v}))
    def test_product_path_no_polling(self):
        p=ROOT/"scripts/smartdish_e_product_owner_off_ui.py";src=p.read_text();tree=ast.parse(src)
        self.assertFalse(any(isinstance(n,ast.While) for n in ast.walk(tree)))
        calls=[ast.unparse(n.func) for n in ast.walk(tree) if isinstance(n,ast.Call)]
        self.assertNotIn("root.update",calls);self.assertNotIn("time.sleep",calls);self.assertNotIn("executor.spin_once",calls)
        self.assertIn("root.mainloop",calls);self.assertIn("root.createfilehandler",calls);self.assertIn("executor.spin",calls)
        self.assertEqual(calls.count("root.after"),1)
        self.assertEqual(calls.count("view.start_button.invoke"),1)
if __name__=="__main__":unittest.main()
