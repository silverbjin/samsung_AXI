import sys,unittest
from pathlib import Path
from types import SimpleNamespace
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_e_arch_safety_executor import PersistentSafetyExecutor
class Fake:
    def __init__(self,context,add=True,shutdown=True):self.context=context;self.calls=[];self.add=add;self.ok=shutdown
    def add_node(self,n):self.calls.append(("add",n));return self.add
    def spin_once(self,timeout_sec):self.calls.append(("spin",timeout_sec))
    def remove_node(self,n):self.calls.append(("remove",n))
    def shutdown(self,timeout_sec):self.calls.append(("shutdown",timeout_sec));return self.ok
class Tests(unittest.TestCase):
    def test_one_registration_and_same_timeout(self):
        node=SimpleNamespace(context=object());f=Fake(node.context)
        x=PersistentSafetyExecutor(node,lambda context:f)
        for _ in range(5):x.spin_once()
        x.close();x.close()
        self.assertEqual(f.calls,[("add",node)]+[("spin",.02)]*5+[("remove",node),("shutdown",2)])
        with self.assertRaisesRegex(RuntimeError,"CLOSED"):x.spin_once()
    def test_add_failure(self):
        n=SimpleNamespace(context=object());f=Fake(n.context,add=False)
        with self.assertRaisesRegex(RuntimeError,"ADD"):PersistentSafetyExecutor(n,lambda context:f)
        self.assertEqual(f.calls,[("add",n),("shutdown",2)])
    def test_shutdown_failure(self):
        n=SimpleNamespace(context=object());f=Fake(n.context,shutdown=False)
        x=PersistentSafetyExecutor(n,lambda context:f)
        with self.assertRaisesRegex(RuntimeError,"SHUTDOWN"):x.close()
        self.assertTrue(x.closed)
if __name__=="__main__":unittest.main()
