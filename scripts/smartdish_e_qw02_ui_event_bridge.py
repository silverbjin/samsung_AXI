"""Linux/WSL Tk file-event bridge. ROS callbacks never call Tk."""
import os,queue,threading
class EventMailbox:
    def __init__(self,capacity=1024,batch=64):
        self.rx,self.tx=os.pipe2(os.O_NONBLOCK|os.O_CLOEXEC)
        self.queue=queue.Queue(maxsize=capacity)
        self.batch=batch;self.fault=None;self.lock=threading.Lock()
        self.posted=0;self.delivered=0;self.wakeups=0
    def wake(self):
        try:os.write(self.tx,b"x")
        except BlockingIOError:pass # already readable
    def fail(self,error):
        with self.lock:
            if self.fault is None:self.fault=str(error)
        self.wake()
    def post(self,item):
        try:self.queue.put_nowait(item)
        except queue.Full:
            self.fail("UI_EVENT_QUEUE_OVERFLOW")
            raise RuntimeError("UI_EVENT_QUEUE_OVERFLOW")
        self.posted+=1;self.wake()
    def drain(self,consume):
        self.wakeups+=1
        try:os.read(self.rx,65536)
        except BlockingIOError:pass
        with self.lock:fault=self.fault
        if fault:raise RuntimeError(fault)
        for _ in range(self.batch):
            try:item=self.queue.get_nowait()
            except queue.Empty:break
            consume(item);self.delivered+=1
        if not self.queue.empty():self.wake()
    def close(self):
        os.close(self.rx);os.close(self.tx)
# Only fields rendered by RecoveryView.on_status. Journal still retains every matching event.
RENDER_KEYS=("profile","schema_version","request_id","state","stack_id","capture_id","action_allowed","remaining_s","ai_status","confidence","raw_status","raw_confidence","thresholds","reason")
def render_key(body):
    import json
    return json.dumps([body.get(k) for k in RENDER_KEYS],sort_keys=True,allow_nan=False,separators=(",",":"))
