"""Hash-pinned native Contact projection candidate; no motion interfaces."""
import ctypes,hashlib,struct
from pathlib import Path
from types import SimpleNamespace as NS
ABI=1
SCOPE="NATIVE_CONTACT_PROJECTION_V1"
def need(ok,reason):
    if not ok:raise ValueError(reason)
def sha(p):
    p=Path(p);need(p.is_file() and not p.is_symlink(),"ARCH_CONTACT_FILE")
    with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
class Projection:
    """Official C++ ROS deserializer; no CDR-layout parser or silent fallback."""
    def __init__(self,path,digest):
        path=Path(path);need(sha(path)==digest,"ARCH_CONTACT_PROJECTION_BINARY")
        self.library_sha256=digest
        self.lib=ctypes.CDLL(str(path.resolve()))
        abi=self.lib.smartdish_projection_abi;abi.argtypes=[];abi.restype=ctypes.c_uint32
        need(abi()==ABI,"ARCH_CONTACT_PROJECTION_ABI")
        self.fn=self.lib.smartdish_project
        self.fn.argtypes=[ctypes.c_int,ctypes.c_char_p,ctypes.c_size_t,ctypes.c_void_p,ctypes.c_size_t]
        self.fn.restype=ctypes.c_int
        self.buffer=ctypes.create_string_buffer(2_000_000)
        self.attempted=0;self.decoded=0;self.failed=0
    def decode_fields(self,payload):
        """Exact ordered native projection, without intermediate ROS-like objects."""
        self.attempted+=1
        try:
            need(type(payload) is bytes and 4<=len(payload)<=2_000_000,"ARCH_CONTACT_PROJECTION_INPUT")
            n=self.fn(1,payload,len(payload),self.buffer,len(self.buffer))
            need(12<=n<=len(self.buffer),"ARCH_CONTACT_PROJECTION_DECODE")
            data=ctypes.string_at(self.buffer,n);sec,ns,count=struct.unpack_from("<iII",data)
            need(count<=(n-12)//8,"ARCH_CONTACT_PROJECTION_COUNT");i=12;hits=[]
            for _ in range(count):
                pair=[]
                for _ in range(2):
                    need(i+4<=n,"ARCH_CONTACT_PROJECTION_LENGTH")
                    length=struct.unpack_from("<I",data,i)[0];i+=4
                    need(i+length<=n,"ARCH_CONTACT_PROJECTION_LENGTH")
                    pair.append(data[i:i+length].decode("utf-8"));i+=length
                hits.append((pair[0],pair[1]))
            need(i==n,"ARCH_CONTACT_PROJECTION_TAIL")
            self.decoded+=1
            return sec,ns,hits
        except Exception:
            self.failed+=1;raise
    def decode(self,payload):
        # Compatibility API for existing independent replay and typed clients.
        sec,ns,hits=self.decode_fields(payload)
        return NS(header=NS(stamp=NS(sec=sec,nanosec=ns)),contacts=[
            NS(collision1=NS(name=a),collision2=NS(name=b)) for a,b in hits])
    def receipt(self,source,run,counts):
        return dict(scope=SCOPE,abi=ABI,source_sha=source,run_id=run,library_sha256=self.library_sha256,
            attempted=self.attempted,decoded=self.decoded,failed=self.failed,contact_counts=dict(counts),
            complete=self.failed==0 and self.attempted==self.decoded==sum(counts.values()) and self.decoded>0,motion_authorization="NONE")
