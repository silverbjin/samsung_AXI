"""Lossless contact-only partition of the actual SmartDish bridge YAML."""
import hashlib,json,re
from pathlib import Path
CONTACT_NODE="ros_gz_bridge_contact"
CORE_NODE="ros_gz_bridge"
SCOPE="CONTACT_ONLY_SEPARATE_BRIDGE_V1"
CONTACTS={f"/smartdish/a04/contact/c{i:03}" for i in range(28)}
COMMANDS={"/cmd_vel","/smartdish/tray/trigger"}
CORE_REQUIRED={"/clock","/odom","/scan","/tf","/joint_states","/imu"}
def need(ok,reason):
    if not ok:raise ValueError("BRIDGE_SPLIT_"+reason)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def partition(rows,*,rx_only=False):
    need(isinstance(rows,list) and all(isinstance(x,dict) for x in rows),"ROWS")
    names=[x["ros_topic_name"] for x in rows]
    need(len(names)==len(set(names)) and len(rows)==(44 if rx_only else 46),"COUNT")
    need({x["ros_topic_name"] for x in rows if x["direction"]!="GZ_TO_ROS"}==(set() if rx_only else COMMANDS),"COMMANDS")
    need(all(x["direction"]=="ROS_TO_GZ" for x in rows if x["ros_topic_name"] in COMMANDS),"COMMAND_DIRECTION")
    core=[];contact=[]
    for x in rows:
        t=x["ros_topic_name"]
        if t in CONTACTS:
            need(x["direction"]=="GZ_TO_ROS" and x["gz_topic_name"]==t and x["ros_type_name"]=="ros_gz_interfaces/msg/Contacts" and x["gz_type_name"]=="gz.msgs.Contacts","CONTACT_TYPE")
            contact.append(dict(x))
        else:
            need(not t.startswith("/smartdish/a04/contact/"),"UNKNOWN_CONTACT")
            core.append(dict(x))
    need({x["ros_topic_name"] for x in contact}==CONTACTS and CORE_REQUIRED<={x["ros_topic_name"] for x in core},"ENDPOINTS")
    od=[x for x in core if x["ros_topic_name"]=="/odom"]
    need(len(od)==1 and od[0]["publisher_queue"]==64,"ODOM_HISTORY")
    indexed={x["ros_topic_name"]:x for x in core+contact}
    need([indexed[t] for t in names]==rows,"PARITY")
    return core,contact
def write_partition(original,out,*,rx_only=False):
    import yaml
    original=Path(original);out=Path(out)
    rows=yaml.safe_load(original.read_text());core,contact=partition(rows,rx_only=rx_only)
    paths=[out/"bridge_core.yaml",out/"bridge_contact.yaml"]
    for p,v in zip(paths,(core,contact)):
        with p.open("x") as f:yaml.safe_dump(v,f,sort_keys=False)
        need(yaml.safe_load(p.read_text())==v,"WRITE")
    return dict(scope=SCOPE,original_sha256=sha(original),core_sha256=sha(paths[0]),contact_sha256=sha(paths[1]),core_topics=len(core),contact_topics=len(contact),rx_only=rx_only,core_node=CORE_NODE,contact_node=CONTACT_NODE,command_topics=[] if rx_only else sorted(COMMANDS),product_acceptance=False)
