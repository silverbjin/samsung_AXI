#!/usr/bin/env python3
"""Bounded no-motion screening of archived actual SDF assets. No ROS motion authority."""
import os,sys,time,json,subprocess,signal,select,statistics,hashlib,xml.etree.ElementTree as E
import yaml
from pathlib import Path
home=Path.home()
old=home/"samsung_AXI_E/generated/smartdish_e/20261202T041805Z-28024"
new=home/".local/state/smartdish-e-product/7e158a1c115da46caaf59174f2ad6b962f623517/runs/20261202T033127Z-22946/a04_live/session/static"
worldold=home/"samsung_AXI_E/src/restaurant_world/worlds/restaurant.sdf"
out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=False)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
paths=[worldold,old/"waffle_pi_rgbd.sdf",new/"world.before_contact.sdf",new/"transfer_robot.before_contact.sdf",new/"world.sdf",new/"transfer_robot.sdf"]
(out/"inputs.json").write_text(json.dumps({str(p):sha(p) for p in paths},indent=2))
assert sha(paths[0])=="44923278beac3d721f2f9efe42f699103f7bb099eb40c38bf1f5f8299ef3fbdf"
assert sha(paths[1])=="4d234c13b7f8c4518b99f4fcba230f874707272d8e4d5e296ea12e032ef49704"
assert sha(paths[4])=="bb3adb4e26cfc9edf246e026ac164af48d8d88fe13fc7a4156b7ad851691ec06"
assert sha(paths[5])=="450deb5d729ae08570ee77c33269d8ea9e1516ff4a5a7827e8ea34353423c482"
def make(arm,d):
    w,r=(paths[0],paths[1]) if arm=="LEGACY" else (paths[2],paths[3]) if arm in ("PHYSICAL","NO_DUP_RGB") else (paths[4],paths[5])
    root=E.parse(w).getroot();world=root.find("world");model=E.parse(r).getroot().find("model");model.set("name","waffle_pi")
    pose=model.find("pose")
    if pose is None:pose=E.SubElement(model,"pose")
    pose.text="-2.60 -2.20 0.02 0 0 0"
    if arm=="NO_DUP_RGB":
        removed=0
        for link in model.findall("link"):
            for s in link.findall("sensor"):
                if s.get("name")=="camera" and s.get("type")=="camera" and s.findtext("update_rate")=="30":
                    link.remove(s);removed+=1
        assert removed==1
    for p in world.findall("plugin"):
        if p.get("name")=="smartdish::A04Observer":
            if arm=="CONTACT":world.remove(p)
            else:
                assert arm=="ECM"
                p.find("output").text=str(d/"ecm")
    world.append(model)
    file=d/"diagnostic.sdf";E.ElementTree(root).write(file,encoding="utf-8",xml_declaration=True)
    return file
def stop(p):
    if p.poll() is None:
        try:os.killpg(p.pid,signal.SIGINT);p.wait(timeout=5)
        except subprocess.TimeoutExpired:
            os.killpg(p.pid,signal.SIGTERM)
            try:p.wait(timeout=3)
            except subprocess.TimeoutExpired:os.killpg(p.pid,signal.SIGKILL);p.wait()
def ns(x):return int(x.get("sec",0))*10**9+int(x.get("nsec",0))
results=[]
for n,arm in enumerate(["LEGACY","ECM_BASE","ECM_BRIDGE","ECM_TYPED1","ECM_TYPED2","ECM_BASE"],1):
    d=out/(str(n)+"-"+arm);d.mkdir();f=make("LEGACY" if arm=="LEGACY" else "ECM",d)
    env=os.environ.copy();env["GZ_PARTITION"]="reg01_"+str(os.getpid())+"_"+str(n)
    env["ROS_DOMAIN_ID"]="231";env["ROS_AUTOMATIC_DISCOVERY_RANGE"]="LOCALHOST"
    env["GZ_SIM_RESOURCE_PATH"]=str(home/"samsung_AXI_E/src/upstream/turtlebot3_simulations/turtlebot3_gazebo/models")+":"+env.get("GZ_SIM_RESOURCE_PATH","")
    config=yaml.safe_load(((home/"samsung_AXI_E/src/restaurant_bringup/config/bridge.yaml") if arm=="LEGACY" else (new/"live_bridge.yaml")).read_text())
    config=[v for v in config if v["direction"]=="GZ_TO_ROS" and (arm!="ECM_BASE" or "/smartdish/a04/contact/" not in v["ros_topic_name"])]
    assert all(v["direction"]=="GZ_TO_ROS" and v["ros_topic_name"]!="/cmd_vel" for v in config)
    bridgefile=d/"readonly_bridge.yaml";bridgefile.write_text(yaml.safe_dump(config))
    contact=[v["ros_topic_name"] for v in config if v["ros_type_name"]=="ros_gz_interfaces/msg/Contacts"]
    subscriber=d/"subscriber.py"
    subscriber.write_text("""import json,sys,time,signal
from pathlib import Path
import rclpy
from ros_gz_interfaces.msg import Contacts
from rclpy.qos import qos_profile_sensor_data
rclpy.init();n=rclpy.create_node('reg01_typed_'+sys.argv[2])
ts=json.loads(sys.argv[1]);counts=dict.fromkeys(ts,0);subs=[]
def cb(m,t):
 counts[t]+=1
for t in ts:subs.append(n.create_subscription(Contacts,t,lambda m,t=t:cb(m,t),qos_profile_sensor_data))
start=time.process_time_ns();deadline=time.monotonic()+40
try:
 while rclpy.ok() and time.monotonic()<deadline:rclpy.spin_once(n,timeout_sec=.1)
except (KeyboardInterrupt,Exception):pass
finally:
 print(json.dumps(dict(counts=counts,total=sum(counts.values()),process_cpu_s=(time.process_time_ns()-start)/1e9)),flush=True)
 n.destroy_node()
 if rclpy.ok():rclpy.shutdown()
""")
    with (d/"server.log").open("w") as log,(d/"stats.err").open("w") as err,(d/"stats.jsonl").open("w") as raw:
        p=subprocess.Popen(["gz","sim","-r","-s","-v2",str(f)],env=env,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
        q=None;rows=[];error=None;extra=[];logs=[];gui=None;bridge=None;subs=[]
        try:
            deadline=time.monotonic()+18
            while time.monotonic()<deadline:
                if p.poll() is not None:raise RuntimeError("server exit")
                try:
                    t=subprocess.check_output(["gz","topic","-l"],env=env,text=True,timeout=3)
                    if "/world/restaurant/stats" in t.splitlines():break
                except subprocess.SubprocessError:pass
                time.sleep(.5)
            else:raise RuntimeError("no stats")
            def spawn(args,name):
                fp=(d/(name+".log")).open("w");logs.append(fp)
                child=subprocess.Popen(args,env=env,stdout=fp,stderr=subprocess.STDOUT,start_new_session=True);extra.append(child);return child
            gui=spawn(["gz","sim","-g","-v2"],"gui")
            bridge=spawn(["ros2","run","ros_gz_bridge","parameter_bridge","--ros-args","-p","config_file:="+str(bridgefile)],"bridge")
            for j in range({"ECM_TYPED1":1,"ECM_TYPED2":2}.get(arm,0)):
                subs.append(spawn(["/usr/bin/python3",str(subscriber),json.dumps(contact),str(j)],"subscriber"+str(j)))
            q=subprocess.Popen(["stdbuf","-oL","gz","topic","-e","-t","/world/restaurant/stats","--json-output"],env=env,stdout=subprocess.PIPE,stderr=err,start_new_session=True)
            dec=json.JSONDecoder();buf="";start=time.monotonic();deadline=start+22
            while time.monotonic()<deadline:
                if p.poll() is not None or q.poll() is not None or gui.poll() is not None or bridge.poll() is not None or any(v.poll() is not None for v in subs):raise RuntimeError("process exit")
                if not select.select([q.stdout],[],[],.2)[0]:continue
                chunk=os.read(q.stdout.fileno(),65536)
                if not chunk:break
                buf+=chunk.decode()
                while buf.strip():
                    buf=buf.lstrip()
                    try:r,k=dec.raw_decode(buf)
                    except ValueError:break
                    buf=buf[k:];t=time.monotonic_ns();raw.write(json.dumps({"steady_ns":t,"stats":r})+"\n")
                    if t/1e9-start>=12:rows.append((t,ns(r.get("simTime",{})),ns(r.get("realTime",{})),r.get("paused",False)))
        except Exception as e:error=repr(e)
        finally:
            if q:stop(q)
            for child in reversed(extra):stop(child)
            stop(p)
            for fp in logs:fp.close()
        r={"arm":arm,"samples":len(rows),"server_rc":p.returncode,"error":error,"sdf_sha256":sha(f)}
        r["gui_rc"]=gui.returncode if gui else None;r["bridge_rc"]=bridge.returncode if bridge else None
        r["contact_topics"]=len(contact);r["subscriber_receipts"]=[]
        for j in range(len(subs)):
            try:r["subscriber_receipts"].append(json.loads((d/("subscriber"+str(j)+".log")).read_text().splitlines()[-1]))
            except Exception as e:r["subscriber_receipts"].append({"error":repr(e)})
        if len(rows)>20:
            x,y=rows[0],rows[-1];ds=y[1]-x[1];dr=y[2]-x[2];dw=y[0]-x[0]
            if min(ds,dr,dw)>0:
                r.update(native=ds/dr,steady=ds/dw,sim_s=ds/1e9,real_s=dr/1e9,paused=sum(z[3] for z in rows),rewinds=sum(v[1]<u[1] or v[2]<u[2] for u,v in zip(rows,rows[1:])))
        results.append(r);(out/"results.json").write_text(json.dumps(results,indent=2)+"\n");print(json.dumps(r),flush=True)
print("REG01_SCREEN_COMPLETE",flush=True)
