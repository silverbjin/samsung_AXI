import socket,time,unittest
from socket_pump import SocketPump
class PumpTest(unittest.TestCase):
    def test_order_and_eof(self):
        a,b=socket.socketpair();p=SocketPump(a,8)
        try:
            p.start();b.sendall(b"first");b.sendall(b"second");b.shutdown(socket.SHUT_WR)
            self.assertTrue(p.eof.wait(1));out=b""
            while (x:=p.pop()) is not None:out+=x
            self.assertEqual(out,b"firstsecond");self.assertIsNone(p.error)
        finally:p.abort();a.close();b.close()
    def test_overflow(self):
        a,b=socket.socketpair();p=SocketPump(a,1)
        try:
            p.start();b.sendall(b"a")
            end=time.monotonic()+1
            while p.high_water<1 and time.monotonic()<end:time.sleep(.001)
            self.assertEqual(p.high_water,1);b.sendall(b"b")
            self.assertTrue(p.eof.wait(1));self.assertEqual(p.error,"IPC_QUEUE_OVERFLOW");self.assertEqual(p.pop(),b"a")
        finally:p.abort();a.close();b.close()
if __name__=="__main__":unittest.main()
