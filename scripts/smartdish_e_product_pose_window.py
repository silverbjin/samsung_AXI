"""E-only bounded window of original pose messages; no interpolation or restamping."""
from collections import deque
MAX_GAP_NS=250_000_000
MAX_SKEW_NS=150_000_000
MAX_AGE_S=.5
class PoseWindow:
    def __init__(self,robot,dishes=(),capacity=32):
        if not 2<=capacity<=128:raise ValueError("POSE_QUEUE_CAPACITY")
        self.robot=robot;self.names=(robot,*dishes);self.capacity=capacity
        self.queues={n:deque() for n in self.names}
        self.last_seen={};self.last_accepted={};self.max_depth=0
        self.consumed=0;self.dish_skips=0
    def push(self,pose):
        name=pose["name"]
        if name not in self.queues:return
        stamp=pose["sim_ns"];old=self.last_seen.get(name)
        if old is not None:
            if stamp<old:raise RuntimeError("POSE_EPOCH_REVERSED")
            if stamp==old:return
            if stamp-old>MAX_GAP_NS:raise RuntimeError("ROBOT_POSE_GAP" if name==self.robot else "DISH_POSE_GAP")
        q=self.queues[name]
        if len(q)>=self.capacity:raise RuntimeError("E_POSE_QUEUE_OVERFLOW:"+name)
        q.append(pose);self.last_seen[name]=stamp;self.max_depth=max(self.max_depth,len(q))
    def seed(self,raw):
        for name in self.names:
            if name in raw:self.push(raw[name])
    def oldest(self):
        q=self.queues[self.robot]
        return q[0] if q else None
    def choose(self):
        robot=self.oldest()
        if robot is None:return None
        dishes=[]
        for name in self.names[1:]:
            candidates=[p for p in self.queues[name] if abs(p["sim_ns"]-robot["sim_ns"])<=MAX_SKEW_NS]
            if not candidates:return None
            dishes.append(min(candidates,key=lambda p:(abs(p["sim_ns"]-robot["sim_ns"]),p["sim_ns"])))
        return robot,dishes
    def unresolved_gap(self):
        first=self.oldest()
        anchor=self.last_accepted.get(self.robot,first["sim_ns"] if first else None)
        newest=self.last_seen.get(self.robot)
        return 0 if anchor is None or newest is None else newest-anchor
    def guard_wait(self):
        if self.unresolved_gap()>MAX_GAP_NS:raise RuntimeError("E_POSE_PENDING_GAP")
    def guard_age(self,now):
        first=self.oldest()
        if first is not None and not 0<=now-first["steady_s"]<=MAX_AGE_S:raise RuntimeError("E_PENDING_ROBOT_POSE_STALE")
    def consume(self,robot,dishes):
        selected=[robot,*dishes]
        if len(selected)!=len(self.names):raise RuntimeError("E_POSE_QUEUE_SELECTION")
        for name,pose in zip(self.names,selected):
            q=self.queues[name];stamp=pose["sim_ns"]
            if pose["name"]!=name or not any(p is pose for p in q):raise RuntimeError("E_POSE_QUEUE_SELECTION")
            old=self.last_accepted.get(name)
            if old is not None and not 0<stamp-old<=MAX_GAP_NS:raise RuntimeError("ROBOT_POSE_GAP" if name==self.robot else "DISH_POSE_GAP")
            if name==self.robot and q[0] is not pose:raise RuntimeError("E_POSE_QUEUE_ORDER")
        for name,pose in zip(self.names,selected):
            q=self.queues[name]
            while q:
                if q.popleft() is pose:break
                self.dish_skips+=1
            self.last_accepted[name]=pose["sim_ns"]
        self.consumed+=1
    def receipt(self):
        return dict(capacity=self.capacity,max_depth=self.max_depth,consumed_robot=self.consumed,
                    skipped_older_dish=self.dish_skips,pending={n:len(q) for n,q in self.queues.items()},
                    unresolved_gap_ns=self.unresolved_gap())
