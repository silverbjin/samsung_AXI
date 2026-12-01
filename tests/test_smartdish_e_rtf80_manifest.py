import copy,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_e_rtf80_manifest import compile_fixture,argv
from smartdish_e_arch_session_shadow import manifest
def rows():return manifest({"/smartdish/a04/contact/c%03d"%i:{} for i in range(28)},False)
class Tests(unittest.TestCase):
    def test_exact(self):
        r=compile_fixture(rows());self.assertEqual(len(r),51);self.assertEqual(len(argv(rows())),153)
        self.assertEqual(sum(x["qos"]=="transient" for x in r),1)
        self.assertEqual(sum(x["qos"]=="reliable" for x in r),13)
        self.assertEqual(sum(x["qos"]=="sensor" for x in r),37)
        self.assertTrue(all(x["topic"].startswith("/rtf80_spool_fixture/") for x in r))
        self.assertEqual(compile_fixture(list(reversed(rows()))),r)
    def test_missing(self):
        with self.assertRaises(ValueError):compile_fixture(rows()[:-1])
    def test_duplicate(self):
        r=rows();r[-1]=r[0]
        with self.assertRaises(ValueError):compile_fixture(r)
    def test_mutations(self):
        for k,v in (("qos","reliable"),("type","std_msgs/msg/String"),("required",False),("topic","/cmd_vel")):
            r=rows();r[0][k]=v
            with self.assertRaises(ValueError):compile_fixture(r)
    def test_on_not_off(self):
        with self.assertRaises(ValueError):compile_fixture(manifest({"/smartdish/a04/contact/c%03d"%i:{} for i in range(28)},True))
if __name__=="__main__":unittest.main()
