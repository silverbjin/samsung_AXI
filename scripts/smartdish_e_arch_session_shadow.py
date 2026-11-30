"""CI diagnostic children of the real Product Session, no control interfaces.
The existing live guard stays in charge. Any shadow fault invalidates only this
diagnostic evidence; independent review checks it separately.
"""
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time

COLLECTION=("request","status","nav_goal","nav_result","dish_transfer_request",
    "dish_transfer_result","capture_request","capture_result","ai_check_request",
    "stability","staff_confirm","nav_cancel_request","nav_cancel_result")
DISHES=tuple("smartdish_product_dish_%02d"%i for i in range(3))
POSES=("waffle_pi",*DISHES)
OPTIONAL={"/collection/nav_cancel_request","/collection/nav_cancel_result"}

def manifest(sources):
    rows=[]
    def add(topic,typ,qos):
        rows.append(dict(topic=topic,type=typ,qos=qos,required=topic not in OPTIONAL and topic not in sources))
    for topic,typ,qos in (
        ("/scan","sensor_msgs/msg/LaserScan","sensor"),
        ("/odom","nav_msgs/msg/Odometry","sensor"),
        ("/clock","rosgraph_msgs/msg/Clock","sensor"),
        ("/amcl_pose","geometry_msgs/msg/PoseWithCovarianceStamped","sensor"),
        ("/tf","tf2_msgs/msg/TFMessage","sensor"),
        ("/tf_static","tf2_msgs/msg/TFMessage","transient")):
        add(topic,typ,qos)
    for name in POSES:add("/smartdish/product/gz_pose/"+name,"tf2_msgs/msg/TFMessage","sensor")
    for topic in sorted(sources):add(topic,"ros_gz_interfaces/msg/Contacts","sensor")
    for key in COLLECTION:add("/collection/"+key,"std_msgs/msg/String","reliable")
    if len({r["topic"] for r in rows})!=len(rows) or not sources:
        raise ValueError("ARCH_PRODUCT_MANIFEST")
    return rows

class SessionShadow:
    def __init__(self,root,source,run,sources):
        self.root=Path(root).resolve()
        self.source=source;self.run=run;self.sources=sources
        self.children={};self.errors=[];self.started_ns=None
    def start(self):
        self.started_ns=time.monotonic_ns()
        try:
            self.root.mkdir(parents=True,exist_ok=False)
            config=self.root/"manifest.json"
            config.write_text(json.dumps(manifest(self.sources),indent=2)+"\n")
            def spawn(name,script,args):
                log=(self.root/(name+".log")).open("x")
                try:
                    p=subprocess.Popen([sys.executable,"-u",str(Path(__file__).with_name(script)),*args],
                        stdout=log,stderr=subprocess.STDOUT)
                except BaseException:
                    log.close()
                    raise
                self.children[name]=(p,log)
            spawn("recorder","smartdish_e_arch_recorder_node.py",["--manifest",str(config),
                "--out",str(self.root/"raw"),"--source-sha",self.source,"--run-id",self.run,"--gzip"])
            spawn("tf","smartdish_e_arch_tf_probe_node.py",["--out",str(self.root/"tf"),"--history",
                *[v for name in DISHES for v in ("--dish",name)]])
        except Exception as exc:self.errors.append("START:"+repr(exc))
    def close(self):
        rows={}
        for name,(p,log) in self.children.items():
            try:
                early=p.poll()
                if early is None:p.send_signal(signal.SIGINT)
                rows[name]=dict(pid=p.pid,early_exit=early,forced=False)
            except Exception as exc:self.errors.append(name+":SIGNAL:"+repr(exc))
        for name,(p,log) in self.children.items():
            try:
                row=rows.setdefault(name,dict(pid=p.pid,early_exit=None,forced=False))
                try:p.wait(timeout=15)
                except subprocess.TimeoutExpired:
                    row["forced"]=True;p.kill();p.wait(timeout=3)
                row["exit"]=p.returncode
            except Exception as exc:self.errors.append(name+":WAIT:"+repr(exc))
            finally:log.close()
        receipt=dict(scope="REAL_PRODUCT_SHADOW_ONLY_EXISTING_GUARD_UNCHANGED",
            source_sha=self.source,run_id=self.run,started_ns=self.started_ns,
            closed_ns=time.monotonic_ns(),children=rows,errors=self.errors,
            motion_authorization="NONE",status="REVIEW_REQUIRED")
        try:
            tmp=self.root/"processes.tmp"
            tmp.write_text(json.dumps(receipt,indent=2)+"\n")
            os.replace(tmp,self.root/"processes.json")
        except Exception as exc:self.errors.append("RECEIPT:"+repr(exc))
        return receipt
