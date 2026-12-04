#!/usr/bin/env python3
"""P3 private diagnostic route driver. No public commands, no direct velocity.

This module is not an entrypoint. The existing Owner shell and runtime still
deny ROUTE until the separately reviewed admission and raw reviewer are wired.
Use the real A NavigationBoundary and ProductTransferController in one executor.
"""
import math
import time
from smartdish_qw_to_return_p3_runtime import RouteSequence, LEGS, need

SCOPE = "P3_OWNER_GUI_ROUTE_DIAGNOSTIC_NOT_PRODUCT"
POLICY = "P3_ROUTE_ADMISSION_V2"

def numeric_ack(ack):
    """A's wire ACK uses decimal strings; RouteSequence uses numeric ECM IDs."""
    ids = ack.get("entity_ids")
    need(isinstance(ids,list) and len(ids)==3 and
         all(isinstance(x,str) and x.isascii() and x.isdecimal() and
             0 < int(x) and str(int(x)) == x for x in ids), "TRANSFER_WIRE_IDS")
    return dict(ack,entity_ids=[int(x) for x in ids])

class RouteDriver:
    """One actual arm; all calls must occur on A's owning executor thread.

    live_guard(send=True) verifies fresh graph/CM/clock/scan/odom/STOP.
    live_guard(send=False) verifies active-motion safety without requiring STOP.
    stationary_ready(ids) also checks runtime preflight and raw pose freshness.
    """
    def __init__(self, *, arm, request_id, runtime, witness, trace, shadow,
                 evidence, state, clock, guard, stationary_ready, persist,
                 profile, timing, now=time.monotonic):
        self.seq=RouteSequence(arm)
        self.rid=request_id
        self.rt=runtime
        self.nav=runtime.nav
        self.ctl=runtime.transfer
        self.w=witness
        self.trace=trace
        self.shadow=shadow
        self.e=evidence
        self.state=state
        self.clock=clock
        self.guard=guard
        self.stationary_ready=stationary_ready
        self.persist=persist
        self.profile=profile
        self.timing=timing
        self.now=now
        self.m=evidence["moving"]
        self.results=[]
        self.cancels=[]
        self.started=False
        need(evidence.get("scope")==SCOPE and evidence.get("product_acceptance") is False
             and evidence.get("ai_enabled") is False and evidence.get("motion_authorized") is False
             and evidence.get("navigate_to_pose_goals_sent")==0, "ROUTE_SCOPE")
        need(runtime.armed is False and self.nav.active is None and not self.nav.locked
             and not self.ctl.locked and not self.ctl.active, "ROUTE_START_STATE")
        need(self.ctl.initial is not None and self.ctl.initial["tray_count"]==0
             and self.ctl.initial["table_count"]==3 and self.ctl.stage=="TABLE", "ROUTE_INITIAL_PAYLOAD")
        self.m.update(arm=arm,policy=POLICY,scope=SCOPE,legs=[],accepted=[],transfers=[],
                      cancel_results=[],nav_quiescent=False,route_complete=False)
        self.nav.timeout=float(timing.nav_wall_s)
        self.nav.wait_arrival_within_stop_deadline=True
        self.nav.accepted=self.accepted
        self.nav.result=self.result
        self.nav.cancel_result=self.cancel_result
        self.nav.evidence_hook=self.nav_event
        self.nav.before_send=self.before_send

    def before_send(self,req):
        p=self.seq.pending
        need(not self.seq.failed and p is not None and p["uuid"] is None and
             req["request_id"]==self.rid and req["leg"]==p["leg"] and
             req["destination_id"]==p["destination_id"], "ROUTE_PRE_SEND_ID")
        self.guard(send=True)
        need(self.rt.preflight() and self.nav.client.server_is_ready()
             and not self.ctl.active and not self.ctl.locked and not self.ctl.journal.locked,
             "ROUTE_PRE_SEND_READY")
        if self.seq.loaded:
            need(self.ctl.can_start_leg(req),"ROUTE_TRANSFER_STAGE")
        else:
            # Empty contrast never mutates the transfer controller or fixture.
            need(self.ctl.stage=="TABLE" and self.ctl.loaded_ids is None and
                 not self.ctl.journal.path.exists(),"EMPTY_PAYLOAD_MUTATION")
        return True

    def accepted(self,rid,leg,uid):
        need(rid==self.rid,"ROUTE_REQUEST_ID")
        return self.seq.accepted(leg,uid)

    def nav_event(self,kind,body,at,extra):
        self.trace.nav(kind,body,at,extra)
        row=self.m["legs"][-1]
        self.shadow.nav_event(kind,body,at,extra,row.get("loaded_entity_ids"))
        if kind=="accepted":
            self.m["accepted"].append(dict(body,steady_s=at))
            if self.w.diagnostics is not None:self.w.diagnostics.identity["goal_uuid"]=body["goal_uuid"]
        if kind=="terminal":row["terminal_steady_s"]=at
        if kind=="stop_verified":
            stop=self.rt.physics.stop
            row["post_terminal_stop_dwell_s"]=stop.last_at-max(stop.start,row["terminal_steady_s"])

    def result(self,body):
        self.results.append(body)
        # No publication to the product D FSM or command topics.
    def cancel_result(self,body):
        self.cancels.append(body)
        self.m["cancel_results"].append(body)

    def step(self):
        self.state.get("_tf_check",lambda:None)()
        self.rt.step()
        self.state.get("_tf_check",lambda:None)()
        need(not self.rt.clock_fault and not self.rt.physics.callback_error and
             not self.rt.nav_fault_logged,"ROUTE_EXECUTOR_FAULT")

    def wait_ready(self,ids):
        deadline=self.now()+10.
        while self.now()<deadline:
            self.step()
            if self.stationary_ready(ids):
                self.guard(send=True)
                return
        need(False,"ROUTE_READY_TIMEOUT")

    def leg(self,label,dest,ids):
        self.wait_ready(ids)
        self.seq.authorize(label,dest)
        req=dict(schema_version=2,profile=self.profile,request_id=self.rid,leg=label,destination_id=dest)
        need(self.nav.active is None and not self.nav.locked and self.rt.odom_xy is not None,"ROUTE_NAV_IDLE")
        self.results.clear()
        self.rt.motion=dict(start=self.rt.odom_xy,odom_n=self.rt.odom_n,scan_n=self.rt.scan_n,max_m=0.)
        row=dict(mission=self.rid,request_id=self.rid,leg=label,destination_id=dest,
                 loaded_entity_ids=list(ids) if ids else None,status="STARTED",start_sim_ns=self.clock[-1])
        self.m["legs"].append(row)
        if self.w.diagnostics is not None:
            self.w.diagnostics.identity.update(request_id=self.rid,leg=label,goal_uuid=None)
        self.w.begin("p3_"+label,ids)
        # Set diagnostic authorization only after the live stationary check.
        # Product acceptance and goal_pass stay false throughout.
        self.guard(send=True)
        self.e["motion_authorized"]=True
        self.nav.start(req)
        self.e["navigate_to_pose_goals_sent"]+=1
        deadline=self.now()+self.timing.nav_wall_s+15.
        while self.nav.active is not None and self.now()<deadline:
            self.guard(send=False)
            self.step()
            self.guard(send=False)
            if self.w.active:self.w.sample()
        need(self.nav.active is None and len(self.results)==1,"ROUTE_TERMINAL_MISSING")
        body=self.results[0]
        self.seq.terminal(body)
        need(self.nav.last_receipt is not None and
             self.nav.last_receipt["goal_uuid"]==body["goal_uuid"],"ROUTE_NAV_RECEIPT")
        self.w.end()
        motion=self.rt.motion
        target=self.rt.poses[dest]
        row.update(body,status="SUCCEEDED",end_sim_ns=self.clock[-1],
                   odom_displacement_m=motion["max_m"],odom_samples=self.rt.odom_n-motion["odom_n"],
                   scan_samples=self.rt.scan_n-motion["scan_n"],
                   amcl_error_m=math.dist(self.rt.amcl,(target["x"],target["y"])))
        need(row["odom_displacement_m"]>.25 and row["amcl_error_m"]<=.8
             and row["scan_samples"]>=3 and row["odom_samples"]>=3
             and row.get("post_terminal_stop_dwell_s",0)>=1.,"ROUTE_ARRIVAL_EVIDENCE")
        self.rt.motion=None
        self.persist()
    def empty_wait(self,seconds):
        self.wait_ready(None)
        start=self.now()
        while self.now()-start<seconds:
            self.step()
            self.guard(send=True)
        end=self.now()
        self.m.setdefault("empty_waits",[]).append(dict(continuous_wait_s=end-start,after_leg=self.seq.index,
            wait_started_ns=round(start*1e9),wait_finished_ns=round(end*1e9)))
        self.persist()
    def transfer(self,op,dest,seconds):
        receipt=self.ctl.note_arrival()
        self.wait_ready(self.seq.ids if op=="UNLOAD" else None)
        start=self.now()
        while self.now()-start<seconds:
            self.step()
            self.guard(send=True)
        self.guard(send=True)
        req=dict(schema_version=2,profile=self.profile,request_id=self.rid,stack_id=self.ctl.scene["stack_id"],
                 transfer_id=self.rid+"-"+op,operation=op,destination_id=dest)
        t=self.now()
        self.w.phase=op
        ack=self.ctl.run(req)
        elapsed=self.now()-t
        self.m["transfers"].append(dict(request=req,ack=ack,elapsed_wall_s=elapsed,
            continuous_wait_s=t-start,wait_started_ns=round(start*1e9),wait_finished_ns=round(t*1e9),goal_uuid=receipt["goal_uuid"]))
        self.persist()
        need(ack.get("status")=="ACK" and 0<=elapsed<20.,"ROUTE_TRANSFER_FAILED")
        self.seq.transfer(op,numeric_ack(ack))
        if op=="LOAD":
            need(self.ctl.loaded_ids==self.seq.ids,"ROUTE_LOADED_IDS")
        else:
            need(self.ctl.stage=="RETURNED","ROUTE_UNLOAD_STAGE")

    def fail_closed(self):
        self.seq.fail()
        self.rt.deferred_goal.clear()
        self.ctl.locked=True
        self.nav.locked=True
        self.w.active=False
        if self.nav.active is not None:
            self.nav.abort_pending()
            deadline=self.now()+15.
            while self.nav.active is not None and self.now()<deadline:
                try:self.rt.step()
                except Exception:break
        self.m["cancel_drained"]=self.nav.active is None
        self.m["nav_quiescent"]=False
        if self.nav.active is None:
            try:
                deadline=self.now()+5.
                while self.now()<deadline:
                    self.rt.step()
                    if self.rt.physics.stop.verified(self.now()):
                        self.m["nav_quiescent"]=True
                        break
            except Exception:pass

    def run(self):
        need(not self.started,"ROUTE_SINGLE_USE")
        self.started=True
        try:
            self.leg(*LEGS[0],None)
            if self.seq.loaded:self.transfer("LOAD","T03",10.)
            else:self.empty_wait(10.)
            self.leg(*LEGS[1],self.seq.ids if self.seq.loaded else None)
            if self.seq.loaded:self.transfer("UNLOAD","DISH_RETURN",5.)
            else:self.empty_wait(5.)
            self.leg(*LEGS[2],None)
            self.guard(send=True)
            need(self.seq.complete() and self.nav.active is None and not self.nav.locked
                 and self.e["navigate_to_pose_goals_sent"]==3
                 and len(self.m["accepted"])==3 and self.rt.physics.stop.verified(self.now()),
                 "ROUTE_FINAL")
            self.m["nav_quiescent"]=True
            self.m["route_complete"]=True
            self.m["verdict"]="P3_ACTUAL_ROUTE_COMPLETE_PENDING_INDEPENDENT_REVIEW"
        except BaseException as exc:
            self.m["route_first_error"]=repr(exc)
            self.fail_closed()
            raise
        finally:self.persist()
