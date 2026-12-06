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

SCREEN="34f326ea73489bdcac4603c580b762919090cb3cac05cba9204b03404ff81435"
PRIOR_REVIEW="49f45a7684717aa5bfb84974b5b378177757c4b11a9083a0d62599a9329dcf28"
PRIOR_IMU_SOURCE="d5dbc291f553d5f722ae6d7ec40b399182027b52"
ENV="SMARTDISH_I5_BRIDGE_SPLIT_MANIFEST"
def selected(row,claim):
    if "bridge_partition" not in row and "bridge_partition" not in claim:return False
    need(row.get("bridge_partition")==claim.get("bridge_partition")==SCOPE and row.get("physics_step_ns")==claim.get("physics_step_ns")==2000000,"ADMISSION")
    return True
def candidate(row,claim,i,parent):
    need(selected(row,claim),"MARKER")
    s=i["rtf80_step2ms_bridge_screen"];prior=i["rtf80_step2ms_boundary"]
    d=i["rtf80_step2ms_bridge_product"]
    need(s["status"]=="SCREEN_PARITY_PASS_GAP_NOT_REPRODUCED" and s["receipt_sha256"]==SCREEN and s["product_acceptance"] is False and s["qos_parity"] is True and s["core_message_coverage"] is True,"SCREEN")
    need(prior["review_sha256"]==PRIOR_REVIEW and prior["first_fault"]["reason"]=="E_MOVING_SENSOR_OR_GRAPH" and prior["product_acceptance"] is False and prior["run_id"]!=claim["run_id"],"PRIOR")
    need(row.get("bridge_screen_sha256")==claim.get("bridge_screen_sha256")==d["bridge_screen_sha256"]==SCREEN and d["bridge_partition"]==SCOPE and d["product_acceptance"] is False,"BIND")
    need(d["owner_component"]==i["rtf80_step2ms_product"]["owner_component"] and d["owner_component"]["source_sha"]==PRIOR_IMU_SOURCE and d["imu_reuse_scope"]=="UNCHANGED_PHYSICS_AND_IMU_PATH_BRIDGE_CONTACT_ONLY","IMU_REUSE")
    return d
def prepare(out,route):
    out=Path(out)/"static";original=out/"live_bridge.yaml"
    need(route.get("bridge_partition")==SCOPE and route.get("physics_step_ns")==2000000 and route.get("product_acceptance") is False,"ROUTE")
    v=write_partition(original,out)
    v.update(source_sha=route["source_sha"],run_id=route["run_id"],claim_id=route["claim_id"])
    p=out/"bridge_split_manifest.json"
    with p.open("x") as f:json.dump(v,f,indent=2);f.write("\n")
    return p,v
def verify_files(out,manifest):
    import yaml
    out=Path(out)
    need(manifest["scope"]==SCOPE and manifest["rx_only"] is False and manifest["core_node"]==CORE_NODE and manifest["contact_node"]==CONTACT_NODE and manifest["core_topics"]==18 and manifest["contact_topics"]==28 and manifest["command_topics"]==sorted(COMMANDS),"MANIFEST")
    for name,key in (("live_bridge.yaml","original_sha256"),("bridge_core.yaml","core_sha256"),("bridge_contact.yaml","contact_sha256")):
        need(sha(out/name)==manifest[key],"FILE_HASH")
    base=yaml.safe_load((out/"live_bridge.yaml").read_text());a,b=partition(base)
    need(a==yaml.safe_load((out/"bridge_core.yaml").read_text()) and b==yaml.safe_load((out/"bridge_contact.yaml").read_text()),"CONFIG_PARITY")
    return base
def check_graph(rows,graph):
    need(set(graph)=={x["ros_topic_name"] for x in rows},"GRAPH_SET")
    for x in rows:
        t=x["ros_topic_name"];end=graph[t]
        matching=[v for v in end if v["node"] in (CORE_NODE,CONTACT_NODE)]
        expected=CONTACT_NODE if t in CONTACTS else CORE_NODE
        need(len(matching)==1 and matching[0]["node"]==expected and matching[0]["namespace"]=="/" and matching[0]["topic_type"]==x["ros_type_name"],"GRAPH_"+t)
        if t in CONTACTS or t in ("/clock","/odom","/scan"):need(len(end)==1,"DUPLICATE_WRITER_"+t)
    return True
def snapshot(node,out,e):
    from smartdish_mvp_i5_dds_boundary import endpoint
    out=Path(out);m=json.loads((out/"static/bridge_split_manifest.json").read_text())
    need(m==e["i5_server_probe"]["bridge_partition"] and m["source_sha"]==e["source_sha"] and m["run_id"]==e["run_id"],"GRAPH_ID")
    rows=verify_files(out/"static",m)
    g={x["ros_topic_name"]:[endpoint(v) for v in (node.get_publishers_info_by_topic(x["ros_topic_name"]) if x["direction"]=="GZ_TO_ROS" else node.get_subscriptions_info_by_topic(x["ros_topic_name"]))] for x in rows}
    check_graph(rows,g)
    v=dict(scope=SCOPE,source_sha=e["source_sha"],run_id=e["run_id"],manifest_sha256=sha(out/"static/bridge_split_manifest.json"),graph=g,checked_topics=len(rows),product_acceptance=False,motion_authorization="NONE")
    with (out/"bridge_split_graph.json").open("x") as f:json.dump(v,f,indent=2);f.write("\n")
    return v
def verify_product(out,e,claim):
    out=Path(out);m=json.loads((out/"static/bridge_split_manifest.json").read_text());v=json.loads((out/"bridge_split_graph.json").read_text())
    need(claim.get("bridge_partition")==e["mvp_i3_route_admission"].get("bridge_partition")==m["scope"]==SCOPE and m==e["i5_server_probe"]["bridge_partition"] and m["source_sha"]==v["source_sha"]==e["source_sha"] and m["run_id"]==v["run_id"]==claim["run_id"] and m["claim_id"]==claim["id"] and v["manifest_sha256"]==sha(out/"static/bridge_split_manifest.json") and v["checked_topics"]==46 and v["product_acceptance"] is False and v["motion_authorization"]=="NONE","REVIEW_ID")
    rows=verify_files(out/"static",m);check_graph(rows,v["graph"])
    log=(out/"launch.log").read_text(errors="replace")
    starts=re.findall(r"\[INFO\] \[parameter_bridge-\d+\]: process started with pid \[(\d+)\]",log)
    need(len(starts)==len(set(starts))==2,"TWO_PROCESSES")
    return dict(scope=SCOPE,source_sha=e["source_sha"],run_id=claim["run_id"],checked_topics=46,core_topics=18,contact_topics=28,manifest_sha256=v["manifest_sha256"],graph_sha256=sha(out/"bridge_split_graph.json"),process_ids=[int(x) for x in starts],product_acceptance=False)
