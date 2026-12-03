"""Continuous sensor/contact transport candidate, isolated qualification only.
The caller drains on the owning safety executor, never on a concurrent state writer.
"""
import json
import pathlib
import socket
import subprocess
import time
if __package__:
    from .ingress_reader import Reader, IngressFault
else:
    from ingress_reader import Reader, IngressFault

class ContinuousIngress:
    def __init__(self, binary, topics, session, out, accept, fault):
        self.out = pathlib.Path(out)
        self.reader = Reader(session, topics, accept, fault)
        self.sock, peer = socket.socketpair()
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
        self.sock.setblocking(False)
    def drain(self, max_chunks=16):
        if self.reader.fault:raise IngressFault(self.reader.fault)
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
            self.sock.settimeout(2)
            self.sock.sendall(b"Q")
            deadline=time.monotonic()+5
            while True:
                if time.monotonic()>deadline:self.reader.fail('STOP_TIMEOUT')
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
        self.sock.close()
        if self.child is not None and self.child.poll() is None:
            self.child.terminate()
            try:self.child.wait(timeout=3)
            except subprocess.TimeoutExpired:self.child.kill();self.child.wait(timeout=3)
        if self.log:self.log.close()
