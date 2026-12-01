"""L0 fixture checks use the existing A04 geometry, not synthetic PASS claims."""
from copy import deepcopy
import math
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
# A04 clearance imports the robot package path before A04 moving helpers.
from smartdish_a04_clearance import NOMINAL
from smartdish_robot.product_gazebo_backend import DISH_NAMES, TRAY_TOP, PLATE_HEIGHT
from smartdish_robot.product_physics import ROBOT
from smartdish_e_arch_safety_shadow import evaluate
from smartdish_e_product_pose_window import PoseWindow

NOW = 10.504816
STAMP = 80_450_000_000
GEOM = {"floor":{"lo":[-10,-10,0],"hi":[10,10,0]},"obstacles":[]}

def pose(name, z=0):
    return dict(name=name, xyz=[NOMINAL[0],NOMINAL[1],z], q=[0,0,0,1],
                sim_ns=STAMP, steady_s=NOW-.065669)

def snapshot(loaded=False):
    def edge(parent,child):
        return dict(parent=parent,child=child,stamp_ns=STAMP,xyz=[0,0,0],q=[0,0,0,1])
    d = dict(robot=pose(ROBOT), previous_pose_stamps={ROBOT:STAMP-50_000_000},
        graph=dict(cm_active=True,cmd_vel=["collision_monitor"],cmd_vel_smoothed=["velocity_smoother"],clock_publishers=1),
        scan_at=NOW-.172869,odom_at=NOW-.031926,clock_fault=False,
        contact=dict(seen=True,fault=None),odom_twist=dict(linear=[.1,0,0],angular=[0,0,.2]),
        tf_exact=dict(query_sim_ns=STAMP,map_to_odom=edge("map","odom"),
            odom_to_base=edge("odom","base_footprint"),map_to_base=edge("map","base_footprint")),
        loaded_ids=[11,12,13] if loaded else [],dishes={})
    if loaded:
        for i,n in enumerate(DISH_NAMES):
            d["dishes"][n]=pose(n,TRAY_TOP+PLATE_HEIGHT*(i+.5))
            d["previous_pose_stamps"][n]=STAMP-50_000_000
    return d

class TestShadowSafety(unittest.TestCase):
    def test_normal_current_snapshot(self):
        for loaded in (False,True):
            r=evaluate(snapshot(loaded),GEOM,NOW)
            self.assertEqual(r["faults_or_missing"],[],r)
            self.assertEqual(r["motion_authorization"],"NONE")

    def test_old_queue_red_and_new_matched_fixture(self):
        window=PoseWindow(ROBOT)
        window.push(dict(name=ROBOT,sim_ns=80_250_000_000,steady_s=10.0))
        window.push(pose(ROBOT))
        with self.assertRaisesRegex(RuntimeError,"E_PENDING_ROBOT_POSE_STALE"):
            window.guard_age(NOW)
        r=evaluate(snapshot(),GEOM,NOW)
        self.assertEqual(r["status"],"NO_FAULT_IN_SUPPLIED_SNAPSHOT")
        self.assertEqual(r["existing_live_guard"],"UNCHANGED")

    def test_missing_tf_does_not_hide_clearance_tilt(self):
        d=snapshot()
        d["tf_exact"]=None
        d["robot"]["xyz"][0]=9.99
        d["robot"]["q"]=[math.sin(.1/2),0,0,math.cos(.1/2)]
        r=evaluate(d,GEOM,NOW)
        self.assertEqual(r["checks"]["ACTUAL_MOVING_REGISTRATION"]["status"],"MISSING")
        self.assertEqual(r["checks"]["ACTUAL_MOVING_CLEARANCE"]["status"],"FAIL")
        self.assertEqual(r["checks"]["ACTUAL_ROBOT_TILT"]["status"],"FAIL")

    def test_invalid_current_tf_edge_and_registration(self):
        d=snapshot()
        d["tf_exact"]["map_to_odom"]["stamp_ns"]-=1
        self.assertEqual(evaluate(d,GEOM,NOW)["checks"]["ACTUAL_MOVING_REGISTRATION"]["status"],"MISSING")
        d=snapshot()
        d["tf_exact"]["map_to_base"]["xyz"][0]=.11
        self.assertEqual(evaluate(d,GEOM,NOW)["checks"]["ACTUAL_MOVING_REGISTRATION"]["status"],"FAIL")

    def test_current_sensor_and_graph_failures(self):
        d=snapshot()
        d["scan_at"]=NOW-.81
        d["odom_at"]=NOW-.31
        d["graph"]["cm_active"]=False
        d["clock_fault"]=True
        r=evaluate(d,GEOM,NOW)
        for code in ("SCAN_FRESHNESS","ODOM_FRESHNESS","E_MOVING_SENSOR_OR_GRAPH","CLOCK_EPOCH"):
            self.assertIn(code,r["faults_or_missing"])

    def test_dish_offset_skew_and_identity(self):
        d=snapshot(True)
        d["dishes"][DISH_NAMES[0]]["xyz"][0]+=.02
        d["dishes"][DISH_NAMES[1]]["sim_ns"]-=160_000_000
        r=evaluate(d,GEOM,NOW)
        self.assertEqual(r["checks"]["DISH_RELATIVE_POSE_"+DISH_NAMES[0]]["status"],"FAIL")
        self.assertEqual(r["checks"]["DISH_POSE_SKEW_"+DISH_NAMES[1]]["status"],"FAIL")
        d["loaded_ids"]=[11,11,13]
        self.assertIn("LOADED_ENTITY_ID_CONTRACT",evaluate(d,GEOM,NOW)["faults_or_missing"])

    def test_contact_velocity_and_pose_epoch(self):
        d=snapshot()
        d["contact"]["fault"]="CONTACT_UNEXPECTED"
        d["odom_twist"]["linear"]=[.26,0,0]
        d["previous_pose_stamps"][ROBOT]=STAMP+1
        r=evaluate(d,GEOM,NOW)
        for code in ("CONTACT_OBSERVATION","ACTUAL_VELOCITY_LIMIT","ROBOT_POSE_GAP"):
            self.assertIn(code,r["faults_or_missing"])
        d=snapshot()
        d["robot"]["steady_s"]=NOW-.51
        self.assertIn("RAW_ROBOT_POSE_STALE_OR_INVALID",evaluate(d,GEOM,NOW)["faults_or_missing"])

    def test_missing_required_observation(self):
        d=snapshot()
        d.pop("contact")
        d.pop("tf_exact")
        d.pop("previous_pose_stamps")
        r=evaluate(d,GEOM,NOW)
        self.assertEqual(r["checks"]["CONTACT_OBSERVATION"]["status"],"MISSING")
        self.assertEqual(r["checks"]["ROBOT_POSE_GAP"]["status"],"MISSING")
        self.assertEqual(r["motion_authorization"],"NONE")

if __name__ == "__main__":
    unittest.main()
