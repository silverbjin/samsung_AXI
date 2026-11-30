"""Shadow evaluation of the current safety inputs, independent of PoseWindow.

Reuses the exact existing A04 geometry and safety bounds. Inputs must be
original current observations; this module never grants motion. No runtime
wiring or equivalence claim until actual DDS and physical tests.
"""
import math
from smartdish_a04_motion import (clearance_world, tilt, dish_measure, SPEED,
    ANGULAR, MIN_CLEARANCE, CENTER_LIMIT, TILT_LIMIT, MAX_SKEW_NS, MAX_POSE_GAP_NS)
from smartdish_a04_clearance import NOMINAL, REGISTRATION_MARGIN
from smartdish_robot.product_gazebo_backend import DISH_NAMES
from smartdish_robot.product_physics import ROBOT
from smartdish_e_product_pose_window import MAX_AGE_S


def number(x):
    return type(x) in (int, float) and math.isfinite(x)


def vector(v, n):
    return isinstance(v, (list, tuple)) and len(v) == n and all(number(x) for x in v)


def fresh(now, received, maximum):
    return number(now) and number(received) and 0 <= now-received <= maximum


def valid_pose(p, name, now):
    return (isinstance(p, dict) and p.get("name") == name
        and type(p.get("sim_ns")) is int and p["sim_ns"] > 0
        and vector(p.get("xyz"), 3) and vector(p.get("q"), 4)
        and sum(v*v for v in p["q"]) > 0
        and fresh(now, p.get("steady_s"), MAX_AGE_S))


def evaluate(snapshot, geom, now):
    """Report every evaluable safety predicate even when another is missing."""
    checks = {}
    def put(code, ok, *, available=True, metric=None):
        checks[code] = dict(status=("PASS" if ok else "FAIL") if available else "MISSING",
                            metric=metric)
    def attempt(code, fn):
        try:
            ok, metric = fn()
            put(code, ok, metric=metric)
        except (ValueError, KeyError, TypeError, ArithmeticError, RuntimeError, AttributeError):
            put(code, False, available=False)
    graph = snapshot.get("graph")
    put("E_MOVING_SENSOR_OR_GRAPH", isinstance(graph, dict)
        and graph.get("cm_active") is True
        and graph.get("cmd_vel") == ["collision_monitor"]
        and graph.get("cmd_vel_smoothed") == ["velocity_smoother"]
        and graph.get("clock_publishers") == 1,
        available=isinstance(graph, dict))
    for topic, limit in (("scan", .8), ("odom", .3)):
        received = snapshot.get(topic+"_at")
        put(topic.upper()+"_FRESHNESS", fresh(now, received, limit),
            available=number(received) and number(now),
            metric=now-received if number(received) and number(now) else None)
    clock_fault = snapshot.get("clock_fault")
    put("CLOCK_EPOCH", clock_fault is False, available=type(clock_fault) is bool)
    contact = snapshot.get("contact")
    put("CONTACT_OBSERVATION", isinstance(contact, dict) and contact.get("seen") is True
        and contact.get("fault") is None,
        available=isinstance(contact, dict) and contact.get("seen") is True
            and "fault" in contact)
    robot = snapshot.get("robot")
    robot_ok = valid_pose(robot, ROBOT, now)
    put("RAW_ROBOT_POSE_STALE_OR_INVALID", robot_ok,
        available=isinstance(robot, dict))
    previous = snapshot.get("previous_pose_stamps", {})
    def gap(name, pose):
        old = previous.get(name)
        if type(old) is not int or old <= 0:
            return None
        return pose["sim_ns"] - old
    if robot_ok:
        g = gap(ROBOT, robot)
        put("ROBOT_POSE_GAP", g is not None and 0 <= g <= MAX_POSE_GAP_NS,
            available=g is not None, metric=g)
        def robot_tilt():
            a = tilt(robot["q"])
            return a <= .05, a
        attempt("ACTUAL_ROBOT_TILT", robot_tilt)
        def clearance():
            _, d = clearance_world(geom, robot["xyz"][:2], tilt(robot["q"]))
            return d > MIN_CLEARANCE, d
        attempt("ACTUAL_MOVING_CLEARANCE", clearance)
        def registration():
            tf = snapshot["tf_exact"]
            q = robot["sim_ns"]
            if tf["query_sim_ns"] != q:
                raise ValueError("TF_QUERY_IDENTITY")
            for name, frames in (("map_to_odom", ("map","odom")),
                                 ("odom_to_base", ("odom","base_footprint")),
                                 ("map_to_base", ("map","base_footprint"))):
                edge = tf[name]
                if (edge["stamp_ns"] != q or (edge["parent"],edge["child"]) != frames
                    or not vector(edge["xyz"],3) or not vector(edge["q"],4)
                    or sum(v*v for v in edge["q"]) <= 0):
                    raise ValueError("TF_EDGE_IDENTITY")
            xy = tf["map_to_base"]["xyz"]
            d = math.dist(robot["xyz"][:2], [xy[0]+NOMINAL[0],xy[1]+NOMINAL[1]])
            return d <= REGISTRATION_MARGIN, d
        attempt("ACTUAL_MOVING_REGISTRATION", registration)
    else:
        for code in ("ROBOT_POSE_GAP","ACTUAL_ROBOT_TILT","ACTUAL_MOVING_CLEARANCE",
                     "ACTUAL_MOVING_REGISTRATION"):
            put(code, False, available=False)
    def speed():
        odom = snapshot["odom_twist"]
        if not vector(odom["linear"],3) or not vector(odom["angular"],3):
            raise ValueError("ODOM_INVALID")
        if not fresh(now, snapshot.get("odom_at"), .3):
            raise ValueError("ODOM_STALE")
        v, w = math.sqrt(sum(x*x for x in odom["linear"])), math.sqrt(sum(x*x for x in odom["angular"]))
        return v <= SPEED+.05 and w <= ANGULAR+.10, [v,w]
    attempt("ACTUAL_VELOCITY_LIMIT", speed)
    ids = snapshot.get("loaded_ids")
    ids_ok = isinstance(ids, (list,tuple)) and (len(ids) == 0 or
        (len(ids) == len(DISH_NAMES) and all(type(i) is int and i > 0 for i in ids)
         and len(set(ids)) == len(ids)))
    put("LOADED_ENTITY_ID_CONTRACT", ids_ok, available=ids is not None)
    if ids_ok and ids:
        dishes = snapshot.get("dishes") or {}
        for i, name in enumerate(DISH_NAMES):
            p = dishes.get(name)
            available = valid_pose(p, name, now)
            put("RAW_DISH_POSE_"+name, available, available=isinstance(p, dict))
            if not available or not robot_ok:
                put("DISH_RELATIVE_POSE_"+name, False, available=False)
                continue
            g = gap(name, p)
            put("DISH_POSE_GAP_"+name, g is not None and 0 <= g <= MAX_POSE_GAP_NS,
                available=g is not None, metric=g)
            skew = abs(p["sim_ns"]-robot["sim_ns"])
            put("DISH_POSE_SKEW_"+name, skew <= MAX_SKEW_NS, metric=skew)
            def relative():
                if skew > MAX_SKEW_NS:
                    raise ValueError("DISH_SKEW")
                m = dish_measure(robot,p,i)
                return (m["center_m"] <= CENTER_LIMIT and m["z_error_m"] <= .02
                    and m["tilt_rad"] <= TILT_LIMIT and m["edge_bound_m"] <= .27), {
                    k:m[k] for k in ("center_m","z_error_m","tilt_rad","edge_bound_m")}
            attempt("DISH_RELATIVE_POSE_"+name, relative)
    bad = [k for k,v in checks.items() if v["status"] != "PASS"]
    return dict(scope="SHADOW_LATEST_SAFETY_NOT_LIVE_AUTHORIZATION",
        checks=checks, faults_or_missing=bad,
        status="NO_FAULT_IN_SUPPLIED_SNAPSHOT" if not bad else "FAULT_OR_MISSING",
        motion_authorization="NONE", existing_live_guard="UNCHANGED")
