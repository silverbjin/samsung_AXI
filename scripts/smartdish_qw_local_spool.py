"""POSIX local terminal spool component. No network, launch, or product mutation."""
import contextlib
import fcntl
import hashlib
import json
import os
import tempfile
from pathlib import Path
from smartdish_qw_terminal import canonical, sha, event_id, validate, HASH, require

def file_sha(path):
    with Path(path).open("rb") as f:
        h=hashlib.sha256()
        for chunk in iter(lambda:f.read(1024*1024),b""):
            h.update(chunk)
        return h.hexdigest()

def sync_dir(path):
    fd=os.open(path,os.O_RDONLY|os.O_DIRECTORY)
    try: os.fsync(fd)
    finally: os.close(fd)

def atomic_json(path,value):
    fd,name=tempfile.mkstemp(prefix=".pending-",dir=path.parent)
    try:
        with os.fdopen(fd,"wb") as f:
            f.write(canonical(value)+b"\n")
            f.flush(); os.fsync(f.fileno())
        os.replace(name,path)
        sync_dir(path.parent)
    finally:
        if os.path.exists(name): os.unlink(name)

class Spool:
    """Use a dedicated private POSIX directory owned by the approved dispatcher.
    PENDING survives process restart. ACK means receipt persisted remotely,
    not independent QA or product acceptance.
    """
    def __init__(self,root):
        self.root=Path(root)
        self.root.mkdir(mode=0o700,parents=True,exist_ok=True)
        require(not self.root.is_symlink() and self.root.is_dir(),"SPOOL_ROOT")
        require(self.root.stat().st_uid==os.getuid() and
                self.root.stat().st_mode & 0o077==0,"SPOOL_PERMISSIONS")

    @contextlib.contextmanager
    def locked(self):
        fd=os.open(self.root/".lock",os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
        try:
            fcntl.flock(fd,fcntl.LOCK_EX)
            yield
        finally: os.close(fd)

    def _path(self,eid):
        require(type(eid) is str and HASH.fullmatch(eid),"EVENT_ID")
        return self.root/(eid+".json")

    def _load(self,path):
        require(not path.is_symlink() and path.is_file(),"SPOOL_RECORD")
        r=json.loads(path.read_text())
        require(set(r)=={"event","digest","state","ack_digest"} and
                r["state"] in ("PENDING","ACKED","REJECTED"),"RECORD_SCHEMA")
        require(event_id(r["event"])+".json"==path.name and
                sha(canonical(r["event"]))==r["digest"],"RECORD_DIGEST")
        require((r["state"]=="PENDING" and r["ack_digest"] is None) or
                (r["state"]!="PENDING" and isinstance(r["ack_digest"],str)
                 and HASH.fullmatch(r["ack_digest"])),"RECORD_ACK")
        return r

    def enqueue(self,event,archive,receipt):
        validate(event)
        require(event["event_kind"]=="LOCAL","NOT_LOCAL")
        require(file_sha(archive)==event["artifact_sha256"] and
                file_sha(receipt)==event["receipt_sha256"],"RAW_HASH")
        eid=event_id(event); digest=sha(canonical(event));path=self._path(eid)
        with self.locked():
            if path.exists() or path.is_symlink():
                r=self._load(path)
                return "DUPLICATE_NOOP" if r["digest"]==digest else "HOLD_CONFLICT"
            atomic_json(path,{"event":event,"digest":digest,"state":"PENDING",
                              "ack_digest":None})
            return "PENDING"

    def pending(self):
        with self.locked():
            return [self._load(p) for p in sorted(self.root.glob("*.json"))
                    if self._load(p)["state"]=="PENDING"]

    def acknowledge(self,eid,digest,ack_digest,rejected=False):
        require(type(digest) is str and HASH.fullmatch(digest) and
                type(ack_digest) is str and HASH.fullmatch(ack_digest)
                and type(rejected) is bool,"ACK_FIELDS")
        path=self._path(eid)
        state="REJECTED" if rejected else "ACKED"
        with self.locked():
            r=self._load(path)
            require(r["digest"]==digest,"ACK_EVENT_DIGEST")
            if r["state"]!="PENDING":
                require(r["state"]==state and r["ack_digest"]==ack_digest,"ACK_CONFLICT")
                return "DUPLICATE_NOOP"
            r.update(state=state,ack_digest=ack_digest)
            atomic_json(path,r)
            return state
