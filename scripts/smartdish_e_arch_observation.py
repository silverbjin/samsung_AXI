"""ARCH-G02 shadow recorder: no imports from A/D and no control outputs.

Records ROS CDR bytes without restamping. Only the dedicated recorder process
owns these subscriptions. Failure is sticky; no claim of safety equivalence.
"""
import base64
import hashlib
import gzip
import json
import os
from pathlib import Path
from queue import Empty, Full, Queue
import threading
import time


class MeasuredQueue(Queue):
    """Queue high-water measurement under the existing Queue mutex.
    _put executes only after successful admission; no extra lock or sampling.
    """
    def __init__(self, maxsize):
        super().__init__(maxsize=maxsize)
        self.high_water = 0

    def _put(self, item):
        super()._put(item)
        self.high_water = max(self.high_water, self._qsize())


class RawBuffer:
    """Single producer, single consumer, bounded, non-blocking admission."""
    def __init__(self, capacity):
        if type(capacity) is not int or not 1 <= capacity <= 65536:
            raise ValueError("ARCH_QUEUE_CAPACITY")
        self.queue = MeasuredQueue(maxsize=capacity)
        self.capacity = capacity
        self.received = self.dropped = 0
        self.closed = False

    def offer(self, topic, type_name, payload, receive_steady_ns):
        if self.closed:
            raise RuntimeError("ARCH_BUFFER_CLOSED")
        self.received += 1
        row = (self.received, topic, type_name, bytes(payload), receive_steady_ns)
        try:
            self.queue.put_nowait(row)
            return True
        except Full:
            self.dropped += 1
            return False


class CanonicalRowEncoder:
    """Exact schema-v1 JSONL encoding with bounded immutable token cache.
    No payload or CDR digest cache; all original byte and order contracts remain.
    """
    def __init__(self):
        self.tokens = {}

    def encode(self, seq, topic, typ, payload, received):
        # Keep old json.dumps semantics for noncanonical direct API callers.
        if type(seq) is not int or type(received) is not int or type(topic) is not str or type(typ) is not str:
            row = dict(seq=seq, topic=topic, ros_type=typ, receive_steady_ns=received,
                       cdr_base64=base64.b64encode(payload).decode("ascii"),
                       cdr_sha256=hashlib.sha256(payload).hexdigest())
            return (json.dumps(row, sort_keys=True, allow_nan=False) + "\n").encode()
        key = (topic, typ)
        pair = self.tokens.get(key)
        if pair is None:
            pair = (json.dumps(typ, ensure_ascii=True).encode(),
                    json.dumps(topic, ensure_ascii=True).encode())
            if len(self.tokens) < 256:
                self.tokens[key] = pair
        return (b'{"cdr_base64": "' + base64.b64encode(payload) +
                b'", "cdr_sha256": "' + hashlib.sha256(payload).hexdigest().encode() +
                b'", "receive_steady_ns": ' + str(received).encode() +
                b', "ros_type": ' + pair[0] + b', "seq": ' + str(seq).encode() +
                b', "topic": ' + pair[1] + b'}\n')


class RawRecorder:
    def __init__(self, out, source_sha, run_id, capacity=4096, *, compressed=False):
        if len(source_sha) != 40 or any(c not in "0123456789abcdef" for c in source_sha):
            raise ValueError("ARCH_SOURCE_PIN")
        if not run_id:
            raise ValueError("ARCH_RUN_ID")
        self.out = Path(out)
        self.out.mkdir(parents=True, exist_ok=False)
        self.source_sha, self.run_id = source_sha, run_id
        self.buffer = RawBuffer(capacity)
        self.raw_file = 'raw_dds.jsonl.gz' if compressed else 'raw_dds.jsonl'
        self.compressed = compressed
        self.done = threading.Event()
        self.writer_error = None
        self.written = 0
        self.digest = hashlib.sha256()
        self.thread = threading.Thread(target=self._write, daemon=True)
        self.thread.start()

    def offer(self, topic, type_name, payload, receive_steady_ns=None):
        return self.buffer.offer(topic, type_name, payload,
                                 time.monotonic_ns() if receive_steady_ns is None else receive_steady_ns)

    def _write(self):
        try:
            with (self.out / self.raw_file).open("xb") as f:
                stream = gzip.GzipFile(fileobj=f, mode="wb", compresslevel=1, mtime=0) if self.compressed else f
                pending = bytearray()
                pending_rows = 0
                encoder = CanonicalRowEncoder()
                def flush_batch():
                    nonlocal pending_rows
                    if pending:
                        stream.write(pending)
                        self.digest.update(pending)
                        self.written += pending_rows
                        pending.clear()
                        pending_rows = 0
                try:
                    while not self.done.is_set() or not self.buffer.queue.empty():
                        try:
                            seq, topic, typ, payload, received = self.buffer.queue.get(timeout=.05)
                        except Empty:
                            flush_batch()
                            continue
                        raw = encoder.encode(seq, topic, typ, payload, received)
                        # Bound memory by 64 KiB plus at most one complete original row.
                        # Do not alter JSONL bytes, record order, queue admission or CDR hash.
                        pending.extend(raw)
                        pending_rows += 1
                        if len(pending) >= 65536:
                            flush_batch()
                    flush_batch()
                finally:
                    if self.compressed:
                        stream.close()
                f.flush()
                os.fsync(f.fileno())
        except Exception as exc:
            self.writer_error = type(exc).__name__ + ":" + str(exc)

    def close(self, timeout_s=10):
        self.buffer.closed = True
        self.done.set()
        self.thread.join(timeout_s)
        stopped = not self.thread.is_alive()
        # A running writer cannot safely supply a sealed digest.
        complete = (stopped and self.writer_error is None and self.buffer.dropped == 0
                    and self.written == self.buffer.received and self.written > 0)
        receipt = dict(schema_version=1, scope="SHADOW_RAW_DDS_ONLY_NOT_SAFETY_OR_QA",
                       source_sha=self.source_sha, run_id=self.run_id,
                       received=self.buffer.received, dropped=self.buffer.dropped,
                       written=self.written if stopped else None,
                       capacity=self.buffer.capacity, queue_high_water=self.buffer.queue.high_water if stopped else None,
                       writer_stopped=stopped,
                       writer_error=self.writer_error if stopped else "ARCH_WRITER_TIMEOUT",
                       raw_sha256=self.digest.hexdigest() if stopped else None,
                       raw_file=self.raw_file, raw_compression='gzip' if self.compressed else 'none',
                       recorder_integrity="COMPLETE" if complete else "INCOMPLETE",
                       release_status="HOLD_INDEPENDENT_QA_REQUIRED")
        tmp = self.out / "receipt.tmp"
        tmp.write_text(json.dumps(receipt, indent=2, sort_keys=True) + "\n")
        os.replace(tmp, self.out / "receipt.json")
        return receipt
