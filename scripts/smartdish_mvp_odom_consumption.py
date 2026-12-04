"""I1 preparation: one original Odom stream, consumed by the existing owner thread."""
import math,time
class OdomConsumption:
    def __init__(self,state,clock=time.monotonic):
        self.state=state;self.clock=clock;self.runtime=None;self.latest=None
        self.stamp=None;self.at=None;self.count=0;self.runtime_count=0;self.max_delay=0.;self.last_delay=0.
    def bind(self,callback):
        if self.runtime is not None:raise ValueError("MVP_ODOM_DOUBLE_BIND")
        self.runtime=callback
        if self.latest is not None:
            callback(self.latest,self.at);self.runtime_count+=1
    def apply(self,msg,received):
        stamp=msg.header.stamp.sec*10**9+msg.header.stamp.nanosec
        xy=(msg.pose.pose.position.x,msg.pose.pose.position.y)
        delay=self.clock()-received
        if not all(math.isfinite(v) for v in (*xy,received,delay)) or delay<0 or stamp<0 or (self.stamp is not None and (stamp<=self.stamp or received<=self.at)):
            raise ValueError("MVP_ODOM_CONSUMPTION_INVALID")
        s=self.state
        if s["odom_first"] is None:s["odom_first"]=xy
        s["odom_max"]=max(s["odom_max"],math.dist(xy,s["odom_first"]))
        s["odom"]+=1;s["times"]["odom"]=received;s["odom_msg"]=msg
        self.latest=msg;self.stamp=stamp;self.at=received;self.count+=1
        self.last_delay=delay;self.max_delay=max(self.max_delay,delay)
        if self.runtime is not None:
            self.runtime(msg,received);self.runtime_count+=1
    def summary(self):
        return dict(scope="OWNER_THREAD_SHARED_ORIGINAL_ODOM_NOT_NEW_MOTION_AUTHORITY",count=self.count,runtime_count=self.runtime_count,last_stamp_ns=self.stamp,last_receive_s=self.at,last_consume_delay_s=self.last_delay,max_consume_delay_s=self.max_delay,motion_authorization="NONE")
