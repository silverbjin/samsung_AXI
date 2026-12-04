"""I1 preparation: one original Odom stream, consumed by the existing owner thread."""
import math,time
class OdomConsumption:
    def __init__(self,state,clock=time.monotonic):
        self.state=state;self.clock=clock;self.runtime=None;self.latest=None
        self.stamp=None;self.at=None;self.count=0;self.runtime_count=0;self.max_delay=0.;self.last_delay=0.;self.guard_count=0;self.max_guard_age=0.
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
    def check_runtime(self,runtime,stop):
        if self.at is None or self.runtime is None or self.at!=self.state['times'].get('odom') or self.at!=runtime.odom_at or self.at!=stop.last_at or self.stamp!=stop.last_stamp or self.runtime_count!=runtime.odom_n or runtime.odom_xy!=(self.latest.pose.pose.position.x,self.latest.pose.pose.position.y):
            raise ValueError('MVP_ODOM_CONSUMER_DRIFT')
        age=self.clock()-self.at
        if not math.isfinite(age) or age<0:raise ValueError('MVP_ODOM_CONSUMER_CLOCK')
        self.guard_count+=1;self.max_guard_age=max(self.max_guard_age,age)
    def summary(self):
        return dict(scope="OWNER_THREAD_SHARED_ORIGINAL_ODOM_NOT_NEW_MOTION_AUTHORITY",count=self.count,runtime_count=self.runtime_count,last_stamp_ns=self.stamp,last_receive_s=self.at,last_consume_delay_s=self.last_delay,max_consume_delay_s=self.max_delay,guard_checks=self.guard_count,max_guard_age_s=self.max_guard_age,motion_authorization="NONE")
