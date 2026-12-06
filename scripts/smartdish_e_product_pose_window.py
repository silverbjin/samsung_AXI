"""E-only bounded window of original pose messages; no interpolation or restamping."""
from collections import deque
MAX_GAP_NS=250_000_000
MAX_SKEW_NS=150_000_000
MAX_AGE_S=.5
class PoseWindow:
    def __init__(self,robot,dishes=(),capacity=32,*,bracket=False):
        if not 2<=capacity<=128:raise ValueError("POSE_QUEUE_CAPACITY")
        self.robot=robot;self.names=(robot,*dishes);self.capacity=capacity
        self.queues={n:deque() for n in self.names}
        self.last_seen={};self.last_accepted={};self.max_depth=0
        self.consumed=0;self.dish_skips=0
        self.bracket=bracket;self.seeded_history=0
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
    def seed(self,raw,histories=None):
        # Retain the nearest original predecessor and subsequent fresh original
        # poses at the leg boundary. Do not seed only a later dish and then
        # lock the entire one-to-one pairing at a +77 ms phase offset.
        if not self.bracket or histories is None or self.robot not in raw:
            for name in self.names:
                if name in raw:self.push(raw[name])
            return
        robot=raw[self.robot];self.push(robot);target=robot["sim_ns"]
        for name in self.names[1:]:
            if name not in raw:continue
            newest=raw[name]
            rows=[p for p in histories.get(name,()) if p["sim_ns"]<=newest["sim_ns"]
                  and 0<=newest["steady_s"]-p["steady_s"]<=MAX_AGE_S
                  and p["sim_ns"]>=target-50_000_000]
            before=[p for p in rows if p["sim_ns"]<=target]
            after=[p for p in rows if p["sim_ns"]>target]
            chosen=([before[-1]] if before else [])+after
            if not chosen:chosen=[newest]
            # Original order, bounded queue, and original gap guard apply.
            for p in chosen:self.push(p);self.seeded_history+=1
    def oldest(self):
        q=self.queues[self.robot]
        return q[0] if q else None
    def choose(self,*,fresh_at=None):
        return self._choose(self.oldest(),fresh_at=fresh_at)
    def _choose(self,robot,*,fresh_at=None):
        if robot is None:return None
        dishes=[]
        for name in self.names[1:]:
            q=self.queues[name];target=robot["sim_ns"]
            if self.bracket:
                # Exact sample can be consumed immediately. Otherwise wait
                # for the first original successor, so an early callback
                # cannot force selection of an arbitrarily phased predecessor.
                # This is a stricter evidence join, never interpolation,
                # re-use, restamping or a relaxed physical limit.
                if not q or q[-1]["sim_ns"]<target:return None
                limit=50_000_000
            else:limit=MAX_SKEW_NS
            candidates=[p for p in q if abs(p["sim_ns"]-target)<=limit]
            if not candidates:return None
            nearest=min(candidates,key=lambda p:(abs(p["sim_ns"]-target),p["sim_ns"]))
            # Explicit MVP Owner diagnostic only: preserve the old nearest rule
            # unless it selects a stale original and a fresh original successor
            # already exists in this same bracket. No fabricated timestamp, no
            # extra skew/gap allowance, no robot skip or reuse. If no qualifying
            # successor exists, keep old selection so the live age guard fails.
            if self.bracket and fresh_at is not None and fresh_at-nearest["steady_s"]>MAX_AGE_S:
                prior=self.last_accepted.get(name)
                fresh=[p for p in candidates if p["sim_ns"]>nearest["sim_ns"]
                       and 0<=fresh_at-p["steady_s"]<=MAX_AGE_S
                       and (prior is None or 0<p["sim_ns"]-prior<=MAX_GAP_NS)]
                if fresh:
                    nearest=min(fresh,key=lambda p:(abs(p["sim_ns"]-target),p["sim_ns"]))
            dishes.append(nearest)
        return robot,dishes
    def rejoin(self,now):
        """Only after a complete original bracket is demonstrably impossible.
        No extrapolation, sample reuse, stale bypass, or wider time bounds.
        Never discard the initial anchor, a matchable row, or a TF-wait row.
        Return a proof; caller records it before accepting the next original.
        """
        if not self.bracket or len(self.names)<2 or self.robot not in self.last_accepted:return None
        q=self.queues[self.robot]
        if len(q)<2 or self.choose() is not None:return None
        self.guard_age(now);self.guard_wait()
        blocked=[];anchor=self.last_accepted[self.robot]
        for robot in q:
            t=robot["sim_ns"]
            if not 0<t-anchor<=MAX_GAP_NS or not 0<=now-robot["steady_s"]<=MAX_AGE_S:return None
            selected=self._choose(robot,fresh_at=now)
            if selected is not None:
                if not blocked:return None
                if any(not 0<=now-p["steady_s"]<=MAX_AGE_S or
                       (p["name"] in self.last_accepted and not 0<p["sim_ns"]-self.last_accepted[p["name"]]<=MAX_GAP_NS)
                       for p in selected[1]):return None
                proof=dict(anchor_ns=anchor,discarded=blocked,next_robot=robot,next_dishes=selected[1],
                           decision_steady_s=now,skew_limit_ns=50_000_000,gap_limit_ns=MAX_GAP_NS)
                for _ in blocked:q.popleft()
                self.rejoined_robot=getattr(self,"rejoined_robot",0)+len(blocked)
                return proof
            # A successor strictly beyond the closed bracket proves that no
            # further ordered callback can provide this missing original.
            missing=[]
            for name in self.names[1:]:
                dq=self.queues[name]
                if dq and dq[-1]["sim_ns"]>t+50_000_000 and not any(abs(p["sim_ns"]-t)<=50_000_000 for p in dq):
                    missing.append(dq[-1])
            if not missing:return None
            blocked.append(dict(robot=robot,missing_frontiers=missing))
        return None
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
                    unresolved_gap_ns=self.unresolved_gap(),bracket=self.bracket,seeded_history=self.seeded_history)|({"rejoined_robot":self.rejoined_robot} if getattr(self,"rejoined_robot",0) else {})
