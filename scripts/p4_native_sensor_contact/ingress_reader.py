"""P4 scoped native ingress decoder; caller owns the unchanged safety state.
No ROS control output, no new freshness threshold. Transport faults are sticky.
"""
import collections
import struct
import zlib

HEADER = struct.Struct("<IQIQQQIQ")
MAGIC = 0x53444932
MAX_CDR = 2_000_000

class IngressFault(RuntimeError):
    pass

class Reader:
    def __init__(self, session, topics, accept, fault):
        self.session = session
        self.topics = tuple(topics)
        self.accept = accept
        self.fault_sink = fault
        self.sequence = 0
        self.per = collections.Counter()
        self.last_ns = 0
        self.pending = bytearray()
        self.fault = None

    def fail(self, code):
        if self.fault is None:
            self.fault = "ARCH_NATIVE_INGRESS_" + code
            self.fault_sink(self.fault)
        raise IngressFault(self.fault)

    def feed(self, data, now_ns):
        if self.fault is not None:
            raise IngressFault(self.fault)
        self.pending.extend(data)
        while len(self.pending) >= HEADER.size:
            magic,session,ix,n,p,at,length,crc = HEADER.unpack_from(self.pending)
            if magic != MAGIC or session != self.session: self.fail("IDENTITY")
            if ix >= len(self.topics) or n != self.sequence+1 or p != self.per[ix]+1: self.fail("SEQUENCE")
            if not 4 <= length <= MAX_CDR: self.fail("LENGTH")
            if not self.last_ns <= at <= now_ns: self.fail("RECEIPT_CLOCK")
            end = HEADER.size + length
            if len(self.pending) < end: break
            raw = bytes(self.pending[HEADER.size:end])
            if zlib.crc32(raw) != crc: self.fail("CHECKSUM")
            try:
                self.accept(self.topics[ix], raw, at)
            except Exception:
                self.fail("CONSUMER")
            del self.pending[:end]
            self.sequence = n
            self.per[ix] = p
            self.last_ns = at

    def finish(self, expected, child_exit):
        if self.fault: raise IngressFault(self.fault)
        if self.pending or self.sequence != expected or child_exit != 0:
            self.fail("INCOMPLETE_OR_CHILD_EXIT")
