import sys,unittest
from pathlib import Path
from types import SimpleNamespace as NS
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_mvp_i3_state_parity import Pair,contact_signature
def contact(a="a",b="b"):
    return NS(header=NS(stamp=NS(sec=1,nanosec=2)),contacts=[NS(collision1=NS(name=a),collision2=NS(name=b))])
class State:
    def __init__(self):self.rows=[]
    def on_contact(self,m,t,s,at):self.rows.append((contact_signature(m),t,s,at))
    def snapshot(self):return self.rows
class Tests(unittest.TestCase):
    def pair(self,project):
        return Pair(State(),State(),lambda t,b:contact(),project,{"/contact":{"model":"tray"}})
    def test_exact(self):
        p=self.pair(lambda b:contact());p.feed("/contact",b"raw",100)
        self.assertTrue(p.finish(1)["equal"])
    def test_reverse_pair(self):
        p=self.pair(lambda b:contact("b","a"))
        with self.assertRaisesRegex(ValueError,"CONTACT_SIGNATURE"):p.feed("/contact",b"raw",100)
    def test_state_divergence(self):
        p=self.pair(lambda b:contact());p.feed("/contact",b"raw",100);p.b.rows.clear()
        with self.assertRaisesRegex(ValueError,"PARITY_STATE"):p.finish(1)
    def test_missing(self):
        p=self.pair(lambda b:contact())
        with self.assertRaisesRegex(ValueError,"PARITY_COUNT"):p.finish(1)
if __name__=="__main__":unittest.main()
