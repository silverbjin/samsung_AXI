#!/usr/bin/env python3
"""DBG37: isolated actual Jazzy DDS fault injection. NEVER launch a robot or publish velocity.
Only this test harness publishes fixture Odometry; product code remains unchanged.
"""
import argparse, hashlib, json, math, os, subprocess, sys, time
from pathlib import Path

CASES=("normal","gap_recovery","executor_200ms","executor_550ms","executor_mid_gap",
       "publisher_stop","persistent_gaps","duplicate","reverse_header","nonfinite",
       "moving","short_dwell","cpu_io")
POSITIVE={"normal","gap_recovery","executor_200ms","executor_550ms","executor_mid_gap","cpu_io"}
def need(ok,reason):
    if not ok:raise RuntimeError(reason)
def write(path,obj):
    path.write_text(json.dumps(obj,indent=2,allow_nan=False)+"\n")
def ns(stamp):return stamp.sec*10**9+stamp.nanosec
def scope(case):
    need(case in CASES and os.environ.get("GITHUB_ACTIONS")=="true" and os.environ.get("CI")=="true"
         and not os.environ.get("WSL_DISTRO_NAME") and Path("/.dockerenv").is_file()
         and os.environ.get("SMARTDISH_E_DDS_TEST_ONLY")=="1"
         and os.environ.get("ROS_AUTOMATIC_DISCOVERY_RANGE")=="LOCALHOST"
         and os.environ.get("ROS_DOMAIN_ID")==str(201+CASES.index(case)),"E_DDS_FAULT_CI_SCOPE")
    need(len(os.environ.get("GITHUB_SHA",""))==40 and os.environ.get("GITHUB_RUN_ID","").isdigit(),"E_DDS_ID")
def send(case,root):
    import rclpy
    from nav_msgs.msg import Odometry
    from rclpy.qos import qos_profile_sensor_data
    rclpy.init()
    node=rclpy.create_node("e_dds_fault_fixture_source")
    pub=node.create_publisher(Odometry,"/odom",qos_profile_sensor_data)
    begin=time.monotonic();epoch=None;last=None;next_at=begin
    with (root/"published.jsonl").open("x",buffering=1) as f:
        try:
            while not (root/"stop").exists() and time.monotonic()-begin<25:
                rclpy.spin_once(node,timeout_sec=0.)
                t=time.monotonic()
                if epoch is None and (root/"inject").exists():
                    epoch=t;next_at=t
                    write(root/"publisher_injection.json",dict(case=case,steady_s=t,last_stamp_ns=last))
                elapsed=None if epoch is None else t-epoch
                silence=(elapsed is not None and
                         (case=="publisher_stop" or case=="gap_recovery" and elapsed<.55
                          or case=="short_dwell" and elapsed>=.75))
                if not silence and t>=next_at and pub.get_subscription_count()==1:
                    stamp=time.monotonic_ns()
                    if elapsed is not None and last is not None:
                        if case=="duplicate":stamp=last
                        elif case=="reverse_header":stamp=last-1000000000
                    m=Odometry();m.header.stamp.sec=stamp//1000000000;m.header.stamp.nanosec=stamp%1000000000
                    m.header.frame_id="odom";m.child_frame_id="base_footprint";m.pose.pose.orientation.w=1.
                    velocity=(.02 if case=="moving" else float("nan") if case=="nonfinite" else 0.) if elapsed is not None else 0.
                    m.twist.twist.linear.x=velocity
                    pub.publish(m)
                    f.write(json.dumps(dict(stamp_ns=stamp,sent_s=time.monotonic(),injected=epoch is not None,
                        linear=velocity if math.isfinite(velocity) else "nan"),allow_nan=False)+"\n")
                    last=stamp;next_at=t+(.45 if epoch is not None and case=="persistent_gaps" else .1)
                time.sleep(.005)
            need((root/"stop").exists(),"E_DDS_SOURCE_WATCHDOG")
        finally:
            node.destroy_node()
            if rclpy.ok():rclpy.shutdown()

def load(root):
    # Bounded one-process CPU + actual file I/O. Measure, never infer load from a label.
    start=time.monotonic();cpu=time.process_time();count=0;value=b"x"*1048576
    with (root/"load.bin").open("wb") as f:
        while time.monotonic()-start<3.4:
            for _ in range(24):hashlib.sha256(value).digest()
            f.seek(0);f.write(value);f.flush();os.fsync(f.fileno());count+=len(value)
            if count==len(value):(root/"load_ready").touch()
    (root/"load.bin").unlink()
    write(root/"load_receipt.json",dict(start_s=start,end_s=time.monotonic(),
        cpu_s=time.process_time()-cpu,bytes_written=count))

def verify_case(case,receipt,raw,rx,published,epoch,delay,load_receipt,result,error):
    from smartdish_e_product_final_stop import review_final_stop_record
    gate=receipt["gate_started_s"];deadline=receipt["deadline_s"]
    unique=[r for r in rx if not r["duplicate"]]
    gaps=[b["received_at"]-a["received_at"] for a,b in zip(unique,unique[1:])]
    gap=max(gaps,default=0.)
    sent={r["stamp_ns"]:r["sent_s"] for r in published if r["stamp_ns"]>=0}
    joined=[r for r in rx if not r["duplicate"] and r["sim_ns"] in sent]
    need(len(joined)>0 and all(r["sim_ns"] in sent for r in rx),"E_DDS_CALLBACK_ORIGIN")
    expected=case in POSITIVE
    need(result==expected,"E_DDS_WRONG_OUTCOME:"+case+":"+str(error))
    need(receipt["elapsed_s"]<=3.2,"E_DDS_BUDGET")
    qa=None
    if expected:
        need(error is None and receipt["outcome"]=="VERIFIED","E_DDS_NOT_VERIFIED")
        record=dict(source_sha=os.environ["GITHUB_SHA"],run_id=os.environ["GITHUB_RUN_ID"],receipt=receipt,callbacks=raw)
        qa=review_final_stop_record(record,receipt,record["source_sha"],record["run_id"])
    else:
        need(receipt["outcome"] in ("TIMEOUT","GUARD_FAILED","INVALID"),"E_DDS_NEGATIVE_OUTCOME")
    after=[r for r in published if r["injected"]]
    if case=="normal":
        need(len(after)>=8,"E_DDS_NORMAL_STREAM_MISSING")
    if case=="gap_recovery":
        need(gap>.3 and after and after[0]["sent_s"]-epoch>=.5,"E_DDS_GAP_NOT_OBSERVED")
    if case in ("executor_200ms","executor_550ms","executor_mid_gap"):
        target=.2 if case=="executor_200ms" else .55 if case=="executor_550ms" else .45
        need(delay is not None and delay["elapsed_s"]>=target,"E_DDS_DELAY_NOT_INJECTED")
        need(sum(delay["start_s"]<=p["sent_s"]<=delay["end_s"] for p in published)>=1,"E_DDS_NO_PUBLISH_DURING_BLOCK")
        if case!="executor_200ms":need(gap>.3,"E_DDS_EXECUTOR_GAP_NOT_OBSERVED")
        if case=="executor_550ms":need("STALE_ODOM" in receipt["initial_reasons"],"E_DDS_BASELINE_STALE_NOT_OBSERVED")
    if case=="publisher_stop":
        need(not after and receipt["outcome"]=="TIMEOUT" and receipt["final"]["age_s"]>.3,"E_DDS_STOP_NOT_OBSERVED")
    if case=="persistent_gaps":
        need(sum(x>.3 for x in gaps)>=3 and receipt["outcome"]=="TIMEOUT","E_DDS_PERSISTENT_GAPS_NOT_OBSERVED")
    if case=="duplicate":
        need(sum(r["duplicate"] for r in raw)>=5 and receipt["outcome"]=="TIMEOUT","E_DDS_DUPLICATE_NOT_OBSERVED")
    if case=="reverse_header":
        need(any(b["sim_ns"]<a["sim_ns"] for a,b in zip(rx,rx[1:])) and receipt["final"]["invalid"]
             and error and "ODOM_EPOCH_INVALID" in error,"E_DDS_REVERSE_NOT_OBSERVED")
    if case=="nonfinite":
        need(any("nan" in r["twist"] for r in raw) and error and "NONFINITE_ODOM" in error,"E_DDS_NONFINITE_NOT_OBSERVED")
    if case=="moving":
        need(any(isinstance(r["twist"][0],(int,float)) and r["twist"][0]>.01 for r in raw)
             and receipt["outcome"]=="TIMEOUT","E_DDS_NONZERO_ODOM_NOT_OBSERVED")
    if case=="short_dwell":
        need(len(after)>=3 and after[-1]["sent_s"]-after[0]["sent_s"]<.9
             and receipt["postcheck_dwell_s"]<1. and receipt["outcome"]=="TIMEOUT","E_DDS_SHORT_DWELL_NOT_OBSERVED")
    if case=="cpu_io":
        need(load_receipt and load_receipt["start_s"]<gate and load_receipt["end_s"]>=receipt["last"]["steady_s"]
             and load_receipt["cpu_s"]>.1 and load_receipt["bytes_written"]>=1048576,"E_DDS_LOAD_NOT_OBSERVED")
    return dict(case=case,expected_stop_proof=expected,actual_stop_proof=result,
        outcome=receipt["outcome"],fault=error,raw_count=len(raw),total_callbacks=len(rx),
        unique_joined=len(joined),max_receive_gap_s=gap,independent_stop=qa,
        duration_s=receipt["elapsed_s"],no_goal_client=True,velocity_publishers=0,
        verdict="E_DDS_FAULT_CASE_PASS")

def run(case,root):
    import rclpy
    from smartdish_robot.product_physics import PhysicalOperations
    from smartdish_e_product_final_stop import capture_final_stop
    from smartdish_e_product_manager_gate import stop_snapshot
    root.mkdir(parents=True,exist_ok=False)
    rclpy.init()
    node=rclpy.create_node("e_dds_fault_real_monitor")
    phys=PhysicalOperations();phys.attach(node,[])
    rx=[];raw=[];receipt={};delay=None;result=False;error=None;lp=None;load_receipt=None
    def witness(m,at):
        v=m.twist.twist.linear;w=m.twist.twist.angular
        rx.append(dict(sim_ns=ns(m.header.stamp),received_at=at,duplicate=ns(m.header.stamp)==phys.last_odom_stamp,
             twist=[x if math.isfinite(x) else repr(x) for x in (v.x,v.y,v.z,w.x,w.y,w.z)]))
    phys.odom_witness=witness
    def graph():
        need(node.count_publishers("/cmd_vel")==0 and node.count_publishers("/cmd_vel_nav")==0
             and node.count_publishers("/collection/nav_goal")==0,"E_DDS_TEST_CONTROL_TOPIC_PRESENT")
        need(not any("/navigate_to_pose/_action/" in n for n,_ in node.get_service_names_and_types()),"E_DDS_TEST_ACTION_PRESENT")
    def spin():
        graph()
        need(proc.poll() is None,"E_DDS_SOURCE_EARLY_EXIT")
        rclpy.spin_once(node,timeout_sec=.04)
        if phys.callback_error:raise RuntimeError(phys.callback_error)
    def block(seconds):
        start=time.monotonic();time.sleep(seconds);end=time.monotonic()
        return dict(start_s=start,end_s=end,elapsed_s=end-start,requested_s=seconds)
    with (root/"source.log").open("w") as log:
        proc=subprocess.Popen([sys.executable,__file__,case,str(root),"--publisher"],stdout=log,stderr=subprocess.STDOUT)
        try:
            until=time.monotonic()+8.
            while time.monotonic()<until:
                spin()
                if node.count_publishers("/odom")==1 and len(rx)>=12 and phys.stop.verified(time.monotonic()):break
            else:raise RuntimeError("E_DDS_WARMUP")
            write(root/"warmup.json",stop_snapshot(phys.stop,time.monotonic()))
            if case=="cpu_io":
                lp=subprocess.Popen([sys.executable,__file__,case,str(root),"--load"])
                until=time.monotonic()+2.
                while not (root/"load_ready").exists() and time.monotonic()<until:spin()
                need((root/"load_ready").exists(),"E_DDS_LOAD_START")
            (root/"inject").touch()
            # Confirm the actual source has entered the requested profile without
            # spinning callbacks that could consume its first invalid message.
            until=time.monotonic()+1.
            while not (root/"publisher_injection.json").exists() and time.monotonic()<until:time.sleep(.005)
            need((root/"publisher_injection.json").exists(),"E_DDS_INJECTION_START")
            epoch=json.loads((root/"publisher_injection.json").read_text())["steady_s"]
            if case in ("executor_200ms","executor_550ms"):
                delay=block(.2 if case=="executor_200ms" else .55)
            def guard():
                nonlocal delay
                spin()
                if case=="executor_mid_gap" and delay is None and len(raw)>=4:delay=block(.45)
            try:result=capture_final_stop(phys,guard,receipt,raw)
            except RuntimeError as exc:error=str(exc)
            graph()
        finally:
            (root/"stop").touch()
            try:rc=proc.wait(timeout=4)
            except subprocess.TimeoutExpired:
                proc.kill();proc.wait();rc=-9
            if lp:
                try:load_rc=lp.wait(timeout=5)
                except subprocess.TimeoutExpired:lp.kill();lp.wait();load_rc=-9
                if (root/"load_receipt.json").exists():load_receipt=json.loads((root/"load_receipt.json").read_text())
            else:load_rc=0
            write(root/"raw_gate.json",dict(receipt=receipt,callbacks=raw,error=error,result=result))
            write(root/"received.json",rx)
            write(root/"delay.json",delay)
            write(root/"process_exit.json",dict(publisher=rc,load=load_rc))
            node.destroy_node()
            if rclpy.ok():rclpy.shutdown()
    need(rc==load_rc==0,"E_DDS_TEST_CHILD_EXIT")
    published=[json.loads(line) for line in (root/"published.jsonl").read_text().splitlines()]
    verdict=verify_case(case,receipt,raw,rx,published,epoch,delay,load_receipt,result,error)
    verdict.update(source_sha=os.environ["GITHUB_SHA"],run_id=os.environ["GITHUB_RUN_ID"],
        domain_id=int(os.environ["ROS_DOMAIN_ID"]),scope="ACTUAL_JAZZY_DDS_FIXTURE_NO_NAV_NO_PHYSICAL_PROOF")
    write(root/"verdict.json",verdict)
    print(json.dumps(verdict),flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("case",choices=CASES);p.add_argument("out",type=Path)
    p.add_argument("--publisher",action="store_true");p.add_argument("--load",action="store_true");a=p.parse_args()
    scope(a.case)
    if a.publisher:send(a.case,a.out)
    elif a.load:load(a.out)
    else:run(a.case,a.out)
