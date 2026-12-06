import sys,unittest,tempfile,json
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import smartdish_b_product_evidence_qa as b
from smartdish_mvp_off_acceptance_qa import formal
from smartdish_mvp_off_acceptance_profile import PROFILE

class FormalQATests(unittest.TestCase):
    def test_exact_2ms(self):
        t=np.array([0,2000000,4000000]);it=np.array([1,2,3]);dt=np.full(3,2000000)
        b.check_clock(t,it,dt,step_ns=2000000)
        with self.assertRaisesRegex(ValueError,"ECM_STEP_GAP"):b.check_clock(t,it,dt)
    def test_legacy_1ms(self):
        t=np.array([0,1000000,2000000]);it=np.array([1,2,3]);dt=np.full(3,1000000)
        b.check_clock(t,it,dt)
        with self.assertRaisesRegex(ValueError,"ECM_STEP_GAP"):b.check_clock(t,it,dt,step_ns=2000000)
    def test_active_gap(self):
        with self.assertRaisesRegex(ValueError,"ECM_STEP_GAP"):
            b.check_clock(np.array([0,4000000]),np.array([1,3]),np.full(2,2000000),step_ns=2000000)
    def test_iteration_skip(self):
        with self.assertRaisesRegex(ValueError,"ECM_STEP_GAP"):
            b.check_clock(np.array([0,2000000]),np.array([1,3]),np.full(2,2000000),step_ns=2000000)
    def test_mixed_step(self):
        with self.assertRaisesRegex(ValueError,"ECM_STEP_GAP"):
            b.check_clock(np.array([0,2000000]),np.array([1,2]),np.array([1000000,2000000]),step_ns=2000000)
    def test_unsupported_step(self):
        with self.assertRaisesRegex(ValueError,"ECM_STEP_CONTRACT"):
            b.check_clock(np.array([0,3000000]),np.array([1,2]),np.full(2,3000000),step_ns=3000000)
    def test_formal_not_inferred_from_diagnostic(self):
        self.assertFalse(formal({"mvp_i3_route_admission":{"physics_step_ns":2000000}}))
        self.assertTrue(formal({"mvp_off_acceptance_profile":PROFILE}))
        with self.assertRaisesRegex(ValueError,"PROFILE"):formal({"mvp_off_acceptance_profile":"wrong"})

    def test_detector_scope(self):
        from smartdish_mvp_p00_native_product_review import detector_rows
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"detector.tsv"
            p.write_text("calls\tsteady_ns\tdetector\tmax_contacts\n1\t10\tbullet\t10000\n1000\t20\tbullet\t10000\n2000\t30\tbullet\t10000\n")
            phases={k:dict(steady_lo=t,steady_hi=t) for k,t in zip(("TO_TABLE","TO_RETURN","TO_HOME"),(10,20,30))}
            self.assertEqual(detector_rows([p],phases)["detector"],"bullet")
            p.write_text(p.read_text().replace("bullet","ode",1))
            with self.assertRaises(ValueError):detector_rows([p],phases)
