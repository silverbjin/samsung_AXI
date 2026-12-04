"""Continuous sensor/contact transport candidate, isolated qualification only.
The caller drains on the owning safety executor, never on a concurrent state writer.
"""
import json
import pathlib
import socket
import subprocess
import time
import os
if __package__:
    from .ingress_reader import Reader, IngressFault
    from .socket_pump import SocketPump
else:
    from ingress_reader import Reader, IngressFault
    from socket_pump import SocketPump

class ContinuousIngress:
    def __init__(self, binary, topics, session, out, accept, fault, *, use_pump=None):
        self.out = pathlib.Path(out)
        self.reader = Reader(session, topics, accept, fault)
        self.sock, peer = socket.socketpair()
        self.pump = None
        self.use_pump = (os.environ.get('SMARTDISH_P4_NATIVE_MODE')=='B_NATIVE') if use_pump is None else use_pump
        if type(self.use_pump) is not bool:raise ValueError('NATIVE_PUMP_MODE')
        if self.use_pump:peer.setsockopt(socket.SOL_SOCKET,socket.SO_SNDBUF,2*1024*1024)
        self.child = None
        self.log = None
        try:
            self.log = (self.out/"native.log").open("wb")
            args = [str(binary),str(peer.fileno()),"0",str(self.out/"ready"),str(self.out/"native.json"),str(session)]
            for t,typ in topics.items():args.extend((t,typ))
            self.child = subprocess.Popen(args, pass_fds=(peer.fileno(),),stdout=self.log,stderr=self.log)
        except BaseException:
            self.sock.close()
            if self.log:self.log.close()
            raise
        finally:peer.close()
    def start(self):
        # Discovery/matching is owned by the isolated runner.
        if self.child.poll() is not None:self.reader.fail("CHILD_EXIT")
        self.sock.settimeout(2)
        try:
            self.sock.sendall(b"S")
            if self.sock.recv(1)!=b"R":self.reader.fail("START")
        except OSError:self.reader.fail("START")
        if self.use_pump:
            self.pump=SocketPump(self.sock);self.pump.start()
        else:self.sock.setblocking(False)
    def drain(self, max_chunks=16):
        if self.reader.fault:raise IngressFault(self.reader.fault)
        if self.pump:
            for _ in range(max_chunks):
                b=self.pump.pop()
                if b is None:break
                self.reader.feed(b,time.monotonic_ns())
            if self.pump.error:self.reader.fail(self.pump.error)
            if self.pump.eof.is_set() or self.child.poll() is not None:self.reader.fail('CHILD_EXIT')
            return
        if self.child.poll() is not None:self.reader.fail("CHILD_EXIT")
        for _ in range(max_chunks):
            try:b=self.sock.recv(65536)
            except BlockingIOError:return
            except OSError:self.reader.fail("IPC")
            if not b:self.reader.fail("EOF")
            self.reader.feed(b,time.monotonic_ns())
    def close(self, expected):
        """Controlled diagnostic stop after publisher quiescence and drain."""
        try:
            self.sock.sendall(b"Q")
            deadline=time.monotonic()+5
            if self.pump:
                while not self.pump.eof.is_set() or not self.pump.chunks.empty():
                    if time.monotonic()>deadline:self.reader.fail("STOP_TIMEOUT")
                    b=self.pump.pop()
                    if b is None:time.sleep(.001);continue
                    self.reader.feed(b,time.monotonic_ns())
                if self.pump.error:self.reader.fail(self.pump.error)
                (self.out/"pump_receipt.json").write_text(json.dumps(dict(high_water_chunks=self.pump.high_water,capacity_chunks=self.pump.chunks.maxsize,error=self.pump.error)))
            else:
                self.sock.settimeout(2)
                while True:
                    if time.monotonic()>deadline:self.reader.fail("STOP_TIMEOUT")
                    b=self.sock.recv(65536)
                    if not b:break
                    self.reader.feed(b,time.monotonic_ns())
            rc=self.child.wait(timeout=3)
            if expected is None:
                native=json.loads((self.out/'native.json').read_text())
                if native.get('status')!='COMPLETE' or native.get('received')!=native.get('committed') or native.get('qos_events')!=0:self.reader.fail('NATIVE_TERMINAL')
                expected=native['committed']
            self.reader.finish(expected,rc)
        except (OSError,subprocess.TimeoutExpired):
            self.reader.fail("STOP")
        finally:self.abort()
    def abort(self):
        if self.pump:self.pump.abort()
        self.sock.close()
        if self.child is not None and self.child.poll() is None:
            self.child.terminate()
            try:self.child.wait(timeout=3)
            except subprocess.TimeoutExpired:self.child.kill();self.child.wait(timeout=3)
        if self.log:self.log.close()
