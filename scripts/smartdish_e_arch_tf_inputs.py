"""Read-only latest pose / exact TF acquisition shadow. No control outputs.

One owning ROS executor calls callbacks and probe; never wait for a TF inside
that executor. Existing full raw recorder remains the evidence writer.
"""
import math
import time
from rclpy.time import Time
from rclpy.duration import Duration
from rclpy.qos import qos_profile_sensor_data
from tf2_msgs.msg import TFMessage
from tf2_ros import Buffer, TransformListener, TransformException

POSE_PREFIX = "/smartdish/product/gz_pose/"
EDGES = (("map_to_odom","map","odom"),("odom_to_base","odom","base_footprint"),
         ("map_to_base","map","base_footprint"))


def stamp(t):
    return int(t.header.stamp.sec)*1_000_000_000+int(t.header.stamp.nanosec)


def transform(t):
    p,q=t.transform.translation,t.transform.rotation
    return dict(parent=t.header.frame_id, child=t.child_frame_id, stamp_ns=stamp(t),
        xyz=[p.x,p.y,p.z], q=[q.x,q.y,q.z,q.w])


class LatestPoseTf:
    def __init__(self,node,names):
        if not names or len(set(names)) != len(names):
            raise ValueError("ARCH_POSE_NAMES")
        self.node=node
        self.names=tuple(names)
        self.latest={}
        self.previous={}
        self.raw_tf={}
        self.fault_counts={}
        self.pose_callbacks={}
        self.unmatched_pose_headers={}
        self.buffer=Buffer()
        self.listener=TransformListener(self.buffer,node,spin_thread=False)
        self.subs=[]
        def pose_cb(name):
            def cb(msg):
                self.on_pose(name,msg)
            return cb
        for name in self.names:
            self.subs.append(node.create_subscription(TFMessage,POSE_PREFIX+name,pose_cb(name),
                qos_profile_sensor_data))
        self.subs.append(node.create_subscription(TFMessage,"/tf",self.on_tf,
            qos_profile_sensor_data))

    def fault(self,code):
        self.fault_counts[code]=self.fault_counts.get(code,0)+1

    def on_pose(self,name,msg):
        now=time.monotonic()
        self.pose_callbacks[name]=self.pose_callbacks.get(name,0)+1
        for t in msg.transforms:
            if t.child_frame_id.split("::")[-1].split("/")[-1] != name:
                self.unmatched_pose_headers[name]=self.unmatched_pose_headers.get(name,0)+1
                continue
            v=transform(t)
            q=v["q"]
            if v["stamp_ns"]<=0:
                self.fault("POSE_HEADER_INVALID:"+name)
                continue
            if not all(math.isfinite(x) for x in v["xyz"]+q) or sum(x*x for x in q)<=0:
                self.fault("NONFINITE_RAW_POSE:"+name)
                continue
            old=self.latest.get(name)
            if old is not None:
                if v["stamp_ns"]<old["sim_ns"]:
                    self.fault("POSE_EPOCH_REVERSED:"+name)
                    continue
                if v["stamp_ns"]==old["sim_ns"]:
                    continue
                self.previous[name]=old["sim_ns"]
            self.latest[name]=dict(name=name, xyz=v["xyz"],q=q,sim_ns=v["stamp_ns"],
                steady_s=now, frame_id=v["child"],parent_frame_id=v["parent"])

    def on_tf(self,msg):
        now=time.monotonic()
        for t in msg.transforms:
            for key,parent,child in EDGES[:2]:
                if (t.header.frame_id,t.child_frame_id)==(parent,child):
                    old=self.raw_tf.get(key,{})
                    self.raw_tf[key]=dict(last=transform(t),receive_steady_s=now,
                        count=old.get("count",0)+1)

    def probe(self,sim_ns):
        if type(sim_ns) is not int or sim_ns<=0:
            raise ValueError("ARCH_TF_QUERY_STAMP")
        query=Time(nanoseconds=sim_ns)
        result=dict(query_sim_ns=sim_ns,edges={},complete=False)
        for key,parent,child in EDGES:
            try:
                t=self.buffer.lookup_transform(parent,child,query,timeout=Duration(seconds=0))
                row=transform(t)
                available=(row["stamp_ns"]==sim_ns and row["parent"]==parent and row["child"]==child)
                result["edges"][key]=dict(available=available,transform=row,
                    reason=None if available else "EXACT_HEADER_MISMATCH")
            except TransformException as exc:
                result["edges"][key]=dict(available=False,transform=None,reason=type(exc).__name__)
        result["complete"]=all(v["available"] for v in result["edges"].values())
        if result["complete"]:
            result["tf_exact"]=dict(query_sim_ns=sim_ns,
                **{k:v["transform"] for k,v in result["edges"].items()})
        return result

    def snapshot(self,robot,historical=()):
        latest=self.latest.get(robot)
        return dict(scope="READ_ONLY_TF_INPUT_SHADOW_NO_MOTION_AUTHORIZATION",
            now_steady_s=time.monotonic(),latest=dict(self.latest),previous_pose_stamps=dict(self.previous),
            raw_tf=dict(self.raw_tf),fault_counts=dict(self.fault_counts),
            pose_callbacks=dict(self.pose_callbacks),unmatched_pose_headers=dict(self.unmatched_pose_headers),
            current=self.probe(latest["sim_ns"]) if latest else None,
            historical={str(s):self.probe(s) for s in historical},
            motion_authorization="NONE",existing_live_guard="UNCHANGED")
