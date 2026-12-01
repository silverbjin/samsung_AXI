"""One actual Gazebo entity perturbation, isolated CI negative test only.
No DDS publication, no change to controllers or either safety predicate.
"""
import math,os,subprocess,time,json
from copy import deepcopy
from pathlib import Path
NAME="smartdish_product_dish_02"
def admit():
    return (os.environ.get("GITHUB_ACTIONS")=="true" and os.environ.get("CI")=="true"
        and os.environ.get("SMARTDISH_E_ARCH_PHYSICAL_NEGATIVE")=="dish_offset"
        and os.environ.get("ROS_DOMAIN_ID")=="197" and os.environ.get("ROS_AUTOMATIC_DISCOVERY_RANGE")=="LOCALHOST"
        and os.environ.get("GZ_PARTITION","").startswith("smartdish_a04_e_")
        and Path("/.dockerenv").is_file() and not os.environ.get("WSL_DISTRO_NAME"))
def command(ids,pose):
    if (not isinstance(ids,list) or len(ids)!=3 or len(set(ids))!=3 or any(type(i) is not int or i<=0 for i in ids)
        or pose.get("name")!=NAME or type(pose.get("sim_ns")) is not int or pose["sim_ns"]<=0
        or len(pose["xyz"])!=3 or len(pose["q"])!=4 or not all(type(x) in (int,float) and math.isfinite(x) for x in pose["xyz"]+pose["q"])
        or not any(pose["q"])):raise ValueError("ARCH_DISH_NEGATIVE_INPUT")
    x,y,z=pose["xyz"];qx,qy,qz,qw=pose["q"]
    # Lift the top dish out of its original support; actual Gazebo physics and
    # pose publishers determine the outcome. No synthetic ROS pose is emitted.
    req=f'name: "{NAME}" id: {ids[2]} position {{x: {x} y: {y} z: {z+.15}}} orientation {{x: {qx} y: {qy} z: {qz} w: {qw}}}'
    return ["gz","service","-s","/world/restaurant/set_pose","--reqtype","gz.msgs.Pose","--reptype","gz.msgs.Boolean","--timeout","5000","--req",req]
class DishNegativeProbe:
    def __init__(self,out,*,clock=time.monotonic_ns,launch=subprocess.Popen):
        if not admit():raise RuntimeError("ARCH_DISH_NEGATIVE_CI_SCOPE")
        self.out=Path(out);self.clock=clock;self.launch=launch;self.proc=None;self.log=None;self.record=None
    def write(self):
        tmp=self.out/"dish_negative.tmp";tmp.write_text(json.dumps(self.record,indent=2,allow_nan=False)+"\n");os.replace(tmp,self.out/"dish_negative.json")
    def tick(self,ident,ids,pose,displacement,old_guard,*,samples):
        self.poll()
        if self.record is not None or ident is None or ident["leg"]!="TO_RETURN" or displacement<=.35 or samples<5:return
        now=self.clock()
        if (old_guard["graph_ok"] is not True or old_guard["existing_motion_gate_and_witness_returned"] is not True
            or not 0<=now/1e9-pose["steady_s"]<=.5 or not ident["goal_uuid"]):raise RuntimeError("ARCH_DISH_NEGATIVE_ADMISSION")
        cmd=command(ids,pose)
        self.record=dict(scope="ACTUAL_CI_GAZEBO_DISH_POSE_PERTURBATION",identity=deepcopy(ident),loaded_ids=list(ids),
            original_pose=deepcopy(pose),displacement_m=displacement,old_guard=deepcopy(old_guard),samples=samples,
            requested_ns=now,command=cmd,response=None)
        self.write()
        self.log=(self.out/"dish_negative_service.log").open("x")
        self.proc=self.launch(cmd,stdout=self.log,stderr=subprocess.STDOUT)
    def poll(self):
        if self.proc is None or self.record["response"] is not None:return
        rc=self.proc.poll()
        if rc is None:
            if self.clock()-self.record["requested_ns"]>7_000_000_000:raise RuntimeError("ARCH_DISH_NEGATIVE_SERVICE_TIMEOUT")
            return
        self.log.close();v=(self.out/"dish_negative_service.log").read_text()
        self.record["response"]=dict(exit=rc,received_ns=self.clock(),stdout=v);self.write()
        if rc!=0 or not any(x.strip()=="data: true" for x in v.splitlines()):raise RuntimeError("ARCH_DISH_NEGATIVE_SERVICE_REJECTED")
    def close(self):
        if self.proc is None:return
        if self.proc.poll() is None:
            try:self.proc.wait(timeout=2)
            except subprocess.TimeoutExpired:self.proc.kill();self.proc.wait()
        self.poll()
