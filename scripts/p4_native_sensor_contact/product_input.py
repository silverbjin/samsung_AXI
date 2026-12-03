"""Explicit isolated Native bridge into the existing product safety input owner.
This is not a production launcher or motion permission.
"""
import os
from rclpy.serialization import deserialize_message
from rosidl_runtime_py.utilities import get_message
from .continuous_ingress import ContinuousIngress
from .ingress_reader import IngressFault

def make_native_input(state, sources, projection, *, binary, out, session, prefix):
    if (os.environ.get("ROS_DOMAIN_ID")!="231" or
        os.environ.get("ROS_AUTOMATIC_DISCOVERY_RANGE")!="LOCALHOST" or
        not prefix.startswith("/p4_contract/") or prefix.endswith("/") or projection is None):
        raise ValueError("ARCH_NATIVE_DIAGNOSTIC_SCOPE")
    schema={t:"ros_gz_interfaces/msg/Contacts" for t in sources}
    schema.update({"/scan":"sensor_msgs/msg/LaserScan","/odom":"nav_msgs/msg/Odometry","/clock":"rosgraph_msgs/msg/Clock"})
    types={t:get_message(v) for t,v in schema.items() if t not in sources}
    def accept(full,raw,at):
        t=full[len(prefix):]
        if t in sources:
            try:m=projection.decode(raw)
            except Exception:
                state.fault("ARCH_CONTACT_PROJECTION_DECODE")
                state.contact_fault=state.contact_fault or "ARCH_CONTACT_PROJECTION_DECODE"
                raise
            state.on_contact(m,t,sources[t],at/1e9)
        else:getattr(state,"on_"+t[1:])(deserialize_message(raw,types[t]),at/1e9)
    return ContinuousIngress(binary,{prefix+t:v for t,v in schema.items()},session,out,accept,state.fault)
