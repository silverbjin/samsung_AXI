import sys,unittest,copy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_qw02_table_camera_contract import *
class Tests(unittest.TestCase):
    def inputs(self):
        w=LoadWindow("r","t","s","g1",21,30,40,60)
        legs=[dict(leg=k,start_sim_ns=a,end_sim_ns=b,status="SUCCEEDED",stop_verified=True,request_id="r",goal_uuid=g) for k,a,b,g in zip(LEGS,(10,60,100),(20,90,130),("g1","g2","g3"))]
        t=dict(sim_ns=41,phase="CAPTURING",destination="T03",at_table=True,stop_verified=True,nav_active=False,transfer_verified=True,request_id="r",transfer_id="t",stack_id="s",arrival_uuid="g1",trigger_id="a")
        f=dict(sim_ns=42,trigger_id="a",frame_id="smartdish_tray_optical",width=640,height=480,bytes=921600,rgb_sha256="a"*64)
        m=dict(complete=True,drops=0,raw_trace_sha256="b"*64,start_sim_ns=1,end_sim_ns=140,trigger_count=1,frame_count=1)
        return w,legs,[t],[f],m
    def test_nominal(self):
        r=review(*self.inputs());self.assertEqual(r["nav_frames"],0);self.assertEqual(r["post_load_frames"],1)
    def test_resolution_contract(self):
        w,l,t,f,m=self.inputs()
        self.assertEqual(review(w,l,t,f,m)["width"],640)
        f[0].update(width=320,height=280,bytes=268800)
        with self.assertRaisesRegex(ValueError,"FRAME"):
            review(w,l,t,f,m)
        self.assertEqual(review(w,l,t,f,m,resolution=(320,280))["width"],320)
        with self.assertRaisesRegex(ValueError,"RESOLUTION_POLICY"):
            review(w,l,t,f,m,resolution=(640,360))
    def test_admission(self):
        for field,value in (("phase","TO_RETURN"),("destination","HOME"),("at_table",False),("stop_verified",False),("nav_active",True),("transfer_verified",False)):
            w,l,t,f,m=self.inputs();t[0][field]=value
            with self.assertRaisesRegex(ValueError,"TRIGGER_ADMISSION"):review(w,l,t,f,m)
    def test_bad_frames(self):
        for field,value in (("sim_ns",70),("sim_ns",41),("trigger_id","other"),("rgb_sha256","bad"),("width",320)):
            w,l,t,f,m=self.inputs();f[0][field]=value
            with self.assertRaises(ValueError):review(w,l,t,f,m)
    def test_monitor_and_binding(self):
        for field,value in (("complete",False),("drops",1),("start_sim_ns",11),("end_sim_ns",129),("frame_count",2)):
            w,l,t,f,m=self.inputs();m[field]=value
            with self.assertRaises(ValueError):review(w,l,t,f,m)
        w,l,t,f,m=self.inputs();t[0]["transfer_id"]="other"
        with self.assertRaisesRegex(ValueError,"TRIGGER_ID"):review(w,l,t,f,m)
    def test_stale_before_load(self):
        w,l,t,f,m=self.inputs();t[0]["sim_ns"]=35;t[0]["phase"]="LOADING";f[0]["sim_ns"]=39
        with self.assertRaisesRegex(ValueError,"NO_FRESH_POST_LOAD"):review(w,l,t,f,m)
if __name__=="__main__":unittest.main()
