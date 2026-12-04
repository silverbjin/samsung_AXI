"""Bounded socket transport pump. Only the safety owner mutates input state."""
import queue
import socket
import threading

class SocketPump:
    def __init__(self,sock,capacity=128):
        self.sock=sock
        self.chunks=queue.Queue(maxsize=capacity)
        self.stop=threading.Event()
        self.eof=threading.Event()
        self.error=None
        self.high_water=0
        self.thread=threading.Thread(target=self._run,name="native-ipc-rx",daemon=True)
    def start(self):
        self.sock.settimeout(.1)
        self.thread.start()
    def _run(self):
        try:
            while not self.stop.is_set():
                try:b=self.sock.recv(65536)
                except TimeoutError:continue
                if not b:break
                try:self.chunks.put_nowait(b)
                except queue.Full:
                    self.error="IPC_QUEUE_OVERFLOW";break
                self.high_water=max(self.high_water,self.chunks.qsize())
        except OSError:
            if not self.stop.is_set():self.error="IPC_RECEIVE"
        finally:self.eof.set()
    def pop(self):
        try:return self.chunks.get_nowait()
        except queue.Empty:return None
    def abort(self):
        self.stop.set()
        try:self.sock.shutdown(socket.SHUT_RDWR)
        except OSError:pass
        if self.thread.is_alive():self.thread.join(1)
