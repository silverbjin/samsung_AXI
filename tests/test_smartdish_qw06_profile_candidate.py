import copy,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_qw06_profile_candidate import candidate,verify,summarize,LEGS
def base():
    return {"controller_server":{"ros__parameters":{"FollowPath":{"plugin":"nav2_mppi_controller::MPPIController","motion_model":"DiffDrive","vx_max":.2,"vx_min":-.08,"wz_max":.6,"ax_max":.25,"ax_min":-.25,"az_max":.6,"time_steps":56,"model_dt":.05,"iteration_count":1,"batch_size":2000,"vx_std":.1}}},
            "velocity_smoother":{"ros__parameters":{"max_velocity":[.2,0.,.6],"min_velocity":[-.08,0.,-.6],"max_accel":[.25,0.,.6],"max_decel":[-.25,0.,-.6]}},
            "collision_monitor":{"ros__parameters":{"enabled":True}}}
class Tests(unittest.TestCase):
    def test_single_parameter(self):
        b=base();c=candidate(b)
        self.assertEqual(b["controller_server"]["ros__parameters"]["FollowPath"]["batch_size"],2000)
        self.assertEqual(c["controller_server"]["ros__parameters"]["FollowPath"]["batch_size"],1500)
        self.assertTrue(verify(b,c))
    def test_no_drift(self):
        for mutate in (lambda p:p["controller_server"]["ros__parameters"]["FollowPath"].update(vx_max=.21),lambda p:p["velocity_smoother"]["ros__parameters"]["max_accel"].__setitem__(0,.3),lambda p:p["collision_monitor"]["ros__parameters"].update(enabled=False),lambda p:p["controller_server"]["ros__parameters"]["FollowPath"].update(vx_std=.08)):
            b=base();c=candidate(b);mutate(c)
            with self.assertRaisesRegex(ValueError,"DRIFT"):verify(b,c)
        b=base();b["controller_server"]["ros__parameters"]["FollowPath"]["vx_max"]=.21
        with self.assertRaisesRegex(ValueError,"CAP"):candidate(b)
    def test_trace(self):
        rows=[]
        for leg in LEGS:
            for t in (1,2):
                rows.append(dict(phase="e-product_"+leg,robot_world=dict(sim_ns=t*1000000000,xyz=[t*.1,0.,0.]),odom_linear_mps=.1,odom_angular_radps=.01,clearance_m=.2,relative=[dict(center_m=.005,tilt_rad=.001)]*3 if leg=="TO_RETURN" else []))
        s=summarize(rows);self.assertEqual(s["TO_RETURN"]["near_cap_rows"],0);self.assertAlmostEqual(s["TO_RETURN"]["path_m"],.1)
        r=copy.deepcopy(rows);r[3]["relative"]=[]
        with self.assertRaisesRegex(ValueError,"LOADED_SCOPE"):summarize(r)
        r=copy.deepcopy(rows);r[3]["robot_world"]["sim_ns"]=r[2]["robot_world"]["sim_ns"]
        with self.assertRaisesRegex(ValueError,"SIM_ORDER"):summarize(r)
if __name__=="__main__":unittest.main()
