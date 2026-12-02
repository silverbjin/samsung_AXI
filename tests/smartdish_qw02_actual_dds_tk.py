"""Real ROS DDS -> pipe -> Tk event-loop fixture; no product request publisher."""
import json,sys,threading,time,tkinter as tk
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_e_qw02_ui_event_bridge import EventMailbox,render_key
import rclpy
from rclpy.node import Node
from rclpy.executors import SingleThreadedExecutor
from std_msgs.msg import String
def main():
    rclpy.init()
    sub=Node("qw02_ui_event_receiver");pub=Node("qw02_ui_event_fixture")
    root=tk.Tk();m=EventMailbox();executor=SingleThreadedExecutor(context=sub.context)
    stopping=threading.Event();received=[];rendered=[];errors=[];last=None
    label=tk.StringVar(value="idle");tk.Label(root,textvariable=label).pack()
    topic="/qw02_test/status"
    sub.create_subscription(String,topic,lambda msg:m.post(json.loads(msg.data)),10)
    p=pub.create_publisher(String,topic,10)
    expected=[dict(state="IDLE",request_id="r"),dict(state="IDLE",request_id="r",seq=2),dict(state="TO_TABLE",request_id="r"),dict(state="COMPLETED",request_id="r")]
    def consume(d):
        nonlocal last
        assert threading.current_thread() is threading.main_thread()
        received.append(d);key=render_key(d)
        if key!=last:label.set(d["state"]);rendered.append(d["state"]);last=key
        if d["state"]=="COMPLETED":root.quit()
    def fd(*_):
        try:m.drain(consume)
        except Exception as e:errors.append(repr(e));root.quit()
    def run():
        try:executor.spin()
        except Exception as e:
            if not stopping.is_set():m.fail(e)
    def send():
        # Test-only discovery timer, not part of product UI.
        if p.get_subscription_count()!=1:root.after(100,send);return
        for d in expected:
            msg=String();msg.data=json.dumps(d);p.publish(msg)
    def timeout():errors.append("DDS_TK_TIMEOUT");root.quit()
    root.createfilehandler(m.rx,tk.READABLE,fd)
    assert executor.add_node(sub)
    t=threading.Thread(target=run,daemon=True);t.start()
    root.after(100,send);root.after(10000,timeout)
    try:
        root.mainloop()
        assert not errors,errors
        assert received==expected,(received,expected)
        assert rendered==["IDLE","TO_TABLE","COMPLETED"] and label.get()=="COMPLETED"
        assert m.posted==m.delivered==4
        print("ACTUAL_DDS_TK_EVENT_PASS",json.dumps(dict(received=4,rendered=3,duplicate_skips=1,file_wakeups=m.wakeups,goal_count=0,product_acceptance=False)),flush=True)
    finally:
        stopping.set();assert executor.shutdown(timeout_sec=2);t.join(2);assert not t.is_alive()
        executor.remove_node(sub);root.deletefilehandler(m.rx);m.close();root.destroy();sub.destroy_node();pub.destroy_node();rclpy.shutdown()
if __name__=="__main__":main()
