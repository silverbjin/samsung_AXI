"""Isolated CI actual CPU torch + Jazzy DDS, no Gazebo/Owner/private model."""
import hashlib,json,math,os,signal,subprocess,sys,time
from pathlib import Path

def require(ok,reason):
    if not ok: raise RuntimeError(reason)

def digest(b):return hashlib.sha256(b).hexdigest()
def write(p,d):
    with p.open("x") as f:json.dump(d,f,indent=2,allow_nan=False);f.write("\n")

def scope():
    require(os.environ.get("CI")=="true" and os.environ.get("GITHUB_ACTIONS")=="true"
            and Path("/.dockerenv").is_file() and not os.environ.get("WSL_DISTRO_NAME")
            and os.environ.get("ROS_AUTOMATIC_DISCOVERY_RANGE")=="LOCALHOST","E_CI_TORCH_SCOPE")
    require(Path(sys.executable).resolve()==Path("/usr/bin/python3").resolve(),"E_CI_TORCH_PYTHON")

def child(out,checkpoint,h):
    import rclpy,torch,torchvision,numpy,PIL
    from rclpy.parameter import Parameter
    from smartdish_ai.product_stability_inference_node import ProductStabilityInferenceNode
    from smartdish_e_product_fixture_model import load_fixture
    from smartdish_e_product_owner_scope import C_VERSIONS,FIXTURE_VERSION
    site=Path(os.environ["SMARTDISH_CI_TORCH_SITE"]).resolve()
    for m in (torch,torchvision,numpy,PIL):
        require(m.__version__==C_VERSIONS[m.__name__] and Path(m.__file__).resolve().is_relative_to(site),"E_CI_TORCH_VERSION_OR_ORIGIN")
    require(torch.version.cuda is None,"E_CI_TORCH_CPU")
    torch.set_num_threads(2)
    calls=[]
    def loader(p,**kw):
        require(p==checkpoint and kw=={"owner_gazebo_integration":True},"E_CI_FIXTURE_LOADER_SCOPE")
        actual,version=load_fixture(p,h)
        def predict(rgb,w,height):
            value=actual(rgb,w,height)
            calls.append({"rgb_sha256":digest(rgb),"prediction":list(value)})
            write(out/("predictor_call_%d.json"%len(calls)),calls[-1])
            return value
        return predict,version
    rclpy.init();node=None
    try:
        node=ProductStabilityInferenceNode(parameter_overrides=[Parameter("owner_gazebo_integration",value=True),Parameter("model_path",value=str(checkpoint))],predictor_loader=loader)
        require(node.core.predictor is not None and node.core.model_version==FIXTURE_VERSION,"E_CI_FIXTURE_NOT_LOADED")
        write(out/"loaded.json",dict(scope="CI_SYNTHETIC_TORCH_DDS_ONLY",private_model_loaded=False,model_performance_pass=False,checkpoint_sha256=h,versions=C_VERSIONS,python=sys.executable))
        rclpy.spin(node)
    except KeyboardInterrupt:pass
    finally:
        if node is not None:node.destroy_node()
        if rclpy.ok():rclpy.shutdown()

def parent(out,checkpoint,h):
    import rclpy
    from rclpy.node import Node
    from rclpy.qos import QoSProfile,ReliabilityPolicy,DurabilityPolicy
    from std_msgs.msg import String
    from sensor_msgs.msg import Image
    from smartdish_e_product_owner_scope import FIXTURE_VERSION
    rclpy.init();node=None;proc=None
    with (out/"c_process.log").open("w") as log:
        try:
            env={**os.environ,"PYTHONPATH":os.environ["SMARTDISH_CI_TORCH_SITE"]+":"+os.environ.get("PYTHONPATH","")}
            proc=subprocess.Popen([sys.executable,"-u",__file__,"child",str(out),str(checkpoint),h],env=env,stdout=log,stderr=subprocess.STDOUT)
            node=Node("e_ci_torch_dds_witness")
            qos=QoSProfile(depth=10,reliability=ReliabilityPolicy.RELIABLE,durability=DurabilityPolicy.VOLATILE)
            ip=node.create_publisher(Image,"/smartdish/tray/image_raw",qos)
            cp=node.create_publisher(String,"/collection/capture_result",qos)
            rp=node.create_publisher(String,"/collection/ai_check_request",qos)
            results=[]
            sub=node.create_subscription(String,"/collection/stability",lambda m:results.append(json.loads(m.data)),qos)
            def wait(check,budget):
                end=time.monotonic()+budget
                while time.monotonic()<end:
                    require(proc.poll() is None,"E_CI_C_CHILD_EXIT")
                    rclpy.spin_once(node,timeout_sec=.05)
                    if check():return
                raise RuntimeError("E_CI_DDS_OBSERVATION_TIMEOUT")
            wait(lambda:(out/"loaded.json").is_file() and all(p.get_subscription_count()==1 for p in (ip,cp,rp)) and node.count_publishers("/collection/stability")==1,40)
            raw=bytes([40,50,60])*(640*480)
            frame=Image();frame.header.frame_id="smartdish_tray_optical";frame.header.stamp.sec=1
            frame.width=640;frame.height=480;frame.encoding="rgb8";frame.step=1920;frame.data=raw
            req=dict(schema_version=2,profile="OWNER_PRODUCT_RECOVERY",request_id="ci-synthetic-request",stack_id="ci-stack",transfer_id="ci-load",capture_id="ci-capture",image_stamp_ns=10**9,frame_id=frame.header.frame_id,rgb_sha256=digest(raw))
            cap=dict(req,status="ACK",width=640,height=480,encoding="rgb8",receipt_sha256="a"*64)
            def send(pub,body):
                msg=String();msg.data=json.dumps(body);pub.publish(msg)
            # Actual DDS transports three independently published messages; join may reorder.
            send(rp,req);send(cp,cap);ip.publish(frame)
            wait(lambda:len(results)>=1,8)
            result=results[0]
            require(result["inference_ok"] is True and result["model_version"]==FIXTURE_VERSION and result["rgb_sha256"]==req["rgb_sha256"] and result["raw_status"]=="UNSTABLE" and math.isclose(result["raw_confidence"],.75,abs_tol=1e-5),"E_CI_TORCH_RESULT")
            send(rp,req);send(cp,cap);ip.publish(frame)
            end=time.monotonic()+.75
            while time.monotonic()<end:rclpy.spin_once(node,timeout_sec=.05)
            require(len(results)==1 and len(list(out.glob("predictor_call_*.json")))==1,"E_CI_TORCH_DUPLICATE")
            call=json.loads((out/"predictor_call_1.json").read_text())
            require(call["rgb_sha256"]==req["rgb_sha256"] and call["prediction"]==[result["raw_status"],result["raw_confidence"]],"E_CI_TORCH_CAUSALITY")
            write(out/"dds_result.json",dict(scope="CI_SYNTHETIC_TORCH_DDS_ONLY",source_sha=os.environ["GITHUB_SHA"],run_id=os.environ["GITHUB_RUN_ID"],request=req,result=result,invocations=1,private_model_loaded=False,model_performance_pass=False))
        finally:
            if proc is not None:
                if proc.poll() is None:proc.send_signal(signal.SIGINT)
                try:proc.wait(timeout=10)
                except subprocess.TimeoutExpired:proc.kill();proc.wait()
                write(out/"c_exit.json",dict(exit_code=proc.returncode))
            if node is not None:node.destroy_node()
            if rclpy.ok():rclpy.shutdown()
    require(proc.returncode==0,"E_CI_TORCH_CHILD_EXIT")
    print("E_CI_ACTUAL_CPU_TORCH_DDS_L1_PASS_NO_GAZEBO")

if __name__=="__main__":
    scope()
    mode,root,model,h=sys.argv[1:]
    out=Path(root).resolve();checkpoint=Path(model).resolve()
    require(checkpoint.is_file() and digest(checkpoint.read_bytes())==h,"E_CI_FIXTURE_HASH")
    require(mode in ("child","parent"),"E_CI_TORCH_MODE")
    (child if mode=="child" else parent)(out,checkpoint,h)
