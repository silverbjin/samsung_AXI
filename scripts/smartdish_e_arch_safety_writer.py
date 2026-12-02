"""Bounded nonblocking derived safety-history writer. Raw CDR stays separate."""
import gzip,hashlib,json,os,threading
from contextlib import nullcontext
from pathlib import Path
from queue import Empty,Full
from smartdish_e_arch_observation import MeasuredQueue

class SafetyWriter:
    def __init__(self,tf_out,safety_out,capacity=256,*,offline_tf=False):
        if type(offline_tf) is not bool:raise ValueError('RTF05_WRITER_MODE')
        self.offline_tf=offline_tf
        self.tf=Path(tf_out);self.root=Path(safety_out)
        self.tf.mkdir(parents=True,exist_ok=False);self.root.mkdir(parents=True,exist_ok=False)
        self.q=MeasuredQueue(maxsize=capacity);self.done=threading.Event()
        self.received=0;self.written=0;self.dropped=0;self.error=None
        self.digest=hashlib.sha256();self.thread=threading.Thread(target=self.work,daemon=True)
        self.thread.start()
    def offer(self,row):
        self.received+=1
        try:self.q.put_nowait(row);return True
        except Full:self.dropped+=1;return False
    def work(self):
        try:
            last=-1.
            with (self.root/"history.jsonl.gz").open("xb") as base, (nullcontext(None) if self.offline_tf else (self.tf/"history.jsonl").open("x",buffering=65536)) as tf:
                with gzip.GzipFile(fileobj=base,mode="wb",compresslevel=1,mtime=0) as stream:
                    while not self.done.is_set() or not self.q.empty():
                        try:row=self.q.get(timeout=.05)
                        except Empty:continue
                        b=(json.dumps(row,allow_nan=False,separators=(",",":"))+"\n").encode()
                        stream.write(b);self.digest.update(b);self.written+=1
                        if tf is not None and row["steady_s"]-last>=.1:
                            pose=json.dumps(row["pose_tf"],allow_nan=False,separators=(",",":"))
                            tf.write(pose+"\n")
                            tmp=self.tf/"snapshot.tmp";tmp.write_text(pose);os.replace(tmp,self.tf/"snapshot.json")
                            last=row["steady_s"]
                base.flush();os.fsync(base.fileno())
                if tf is not None:tf.flush();os.fsync(tf.fileno())
        except Exception as exc:self.error=type(exc).__name__+":"+str(exc)
    def close(self):
        self.done.set();self.thread.join(10.)
        stopped=not self.thread.is_alive()
        r=dict(scope="DERIVED_SHADOW_HISTORY_NOT_RAW_CDR",received=self.received,written=self.written if stopped else None,
            dropped=self.dropped,capacity=self.q.maxsize,queue_high_water=self.q.high_water if stopped else None,error=self.error if stopped else "ARCH_SAFETY_WRITER_TIMEOUT",stopped=stopped,
            logical_sha256=self.digest.hexdigest() if stopped else None,
            complete=stopped and self.error is None and self.dropped==0 and self.received==self.written and self.written>0,
            motion_authorization="NONE")
        if self.offline_tf:r["tf_evidence_mode"]="OFFLINE_AFTER_CLEAN_SUPERVISOR"
        (self.root/"writer_receipt.json").write_text(json.dumps(r,indent=2)+"\n")
        return r
