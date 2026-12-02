"""Lossless native spool v1 codec. Offline compatibility path, not an acceptance verdict."""
import hashlib,struct,re,gzip,os
from pathlib import Path
from smartdish_e_arch_observation import CanonicalRowEncoder
MAGIC=b"SDRTF01\n"
HEADER=struct.Struct("<QQIII")
MAX_CDR=2_000_000
MAX_TEXT=512
MAX_ROWS=4_000_000
MAX_TOTAL=2_000_000_000
def need(ok,code):
    if not ok:raise ValueError(code)
def encode(seq,topic,typ,payload,steady):
    t,y=topic.encode(),typ.encode()
    need(type(seq) is int and 0<seq<=MAX_ROWS and type(steady) is int and 0<=steady<2**64,"SPOOL_ID")
    need(0<len(t)<=MAX_TEXT and 0<len(y)<=MAX_TEXT and topic.startswith("/") and re.fullmatch(r"[A-Za-z0-9_/]+",typ) is not None,"SPOOL_TOPIC_TYPE")
    need(type(payload) is bytes and 4<=len(payload)<=MAX_CDR,"SPOOL_PAYLOAD")
    return HEADER.pack(seq,steady,len(t),len(y),len(payload))+hashlib.sha256(payload).digest()+t+y+payload
def exact(f,n):
    v=f.read(n);need(len(v)==n,"SPOOL_TRUNCATED");return v
def records(f,count):
    need(type(count) is int and 0<count<=MAX_ROWS,"SPOOL_COUNT")
    need(exact(f,len(MAGIC))==MAGIC,"SPOOL_MAGIC")
    last=-1;total=len(MAGIC)
    for i in range(1,count+1):
        seq,at,tl,yl,rl=HEADER.unpack(exact(f,HEADER.size))
        need(seq==i and at>=last,"SPOOL_SEQUENCE_TIME");last=at
        need(0<tl<=MAX_TEXT and 0<yl<=MAX_TEXT and 4<=rl<=MAX_CDR,"SPOOL_LENGTH")
        total+=HEADER.size+32+tl+yl+rl;need(total<=MAX_TOTAL,"SPOOL_TOTAL")
        h=exact(f,32);t=exact(f,tl).decode();y=exact(f,yl).decode();b=exact(f,rl)
        need(t.startswith("/") and re.fullmatch(r"[A-Za-z0-9_/]+",y) is not None,"SPOOL_TOPIC_TYPE")
        need(hashlib.sha256(b).digest()==h,"SPOOL_CDR_HASH")
        yield seq,t,y,b,at
    need(not f.read(1),"SPOOL_TRAILING")
def sha(p):
    with Path(p).open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def materialize(src,dst,count,expected_spool_sha,expected_logical_sha=None):
    """Full original legacy JSONL gzip conversion after capture stops; atomic new output."""
    src,dst=Path(src),Path(dst)
    need(src.is_file() and not src.is_symlink() and not dst.exists() and src.resolve()!=dst.resolve(),"SPOOL_PATH")
    need(sha(src)==expected_spool_sha,"SPOOL_FILE_HASH")
    tmp=dst.with_name(dst.name+".tmp");need(not tmp.exists(),"SPOOL_TEMP")
    h=hashlib.sha256();enc=CanonicalRowEncoder();written=0
    try:
        with src.open("rb") as inp,tmp.open("xb") as out:
            with gzip.GzipFile(fileobj=out,mode="wb",compresslevel=1,mtime=0) as gz:
                batch=bytearray()
                for row in records(inp,count):
                    b=enc.encode(*row);h.update(b);batch.extend(b);written+=1
                    if len(batch)>=65536:gz.write(batch);batch.clear()
                if batch:gz.write(batch)
            out.flush();os.fsync(out.fileno())
        need(written==count and sha(src)==expected_spool_sha,"SPOOL_SOURCE_DRIFT")
        logical=h.hexdigest()
        if expected_logical_sha is not None:need(logical==expected_logical_sha,"SPOOL_LOGICAL_HASH")
        with gzip.open(tmp,"rb") as f:need(hashlib.file_digest(f,"sha256").hexdigest()==logical,"SPOOL_OUTPUT_HASH")
        os.link(tmp,dst)
        return dict(scope="SPOOL_LEGACY_MATERIALIZATION_NOT_ACCEPTANCE",count=count,spool_sha256=expected_spool_sha,raw_sha256=logical,raw_file_sha256=sha(dst),motion_authorization="NONE")
    finally:
        if tmp.exists():tmp.unlink()
