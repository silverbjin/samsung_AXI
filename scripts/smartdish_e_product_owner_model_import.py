"""Local import of the ONE approved private checkpoint. No network, training or model loading."""
import argparse,hashlib,os,stat,tempfile
from pathlib import Path

EXPECTED_SHA="6afdcfe526e6dfd7e19e934e9af405d13d2fc4f4f940291ec0ff97cfadd6ab7c"
EXPECTED_BYTES=44786668

def open_regular(path):
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    f=os.fdopen(fd,"rb")
    if not stat.S_ISREG(os.fstat(f.fileno()).st_mode):
        f.close();raise ValueError("MODEL_NOT_REGULAR")
    return f

def verify(path,expected=EXPECTED_SHA,size=EXPECTED_BYTES):
    h=hashlib.sha256();count=0
    with open_regular(path) as f:
        for chunk in iter(lambda:f.read(1024*1024),b""):
            count+=len(chunk);h.update(chunk)
            if count>size:raise ValueError("MODEL_SIZE_MISMATCH")
    if count!=size or h.hexdigest()!=expected:raise ValueError("MODEL_SHA_OR_SIZE_MISMATCH")
    return True

def install(source,dest,*,expected=EXPECTED_SHA,size=EXPECTED_BYTES):
    source,dest=Path(source),Path(dest)
    if not source.is_absolute() or not dest.is_absolute():raise ValueError("MODEL_ABSOLUTE_PATH_REQUIRED")
    if dest.is_symlink():raise ValueError("MODEL_DEST_SYMLINK")
    if dest.exists():
        verify(dest,expected,size)
        return "REUSED"
    if source.is_symlink():raise ValueError("MODEL_SOURCE_SYMLINK")
    if dest.parent.is_symlink():raise ValueError("MODEL_DIR_SYMLINK")
    dest.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    if dest.parent.is_symlink():raise ValueError("MODEL_DIR_SYMLINK")
    temp=None
    try:
        # Same filesystem, exclusive temp, copy once and verify copied bytes.
        with tempfile.NamedTemporaryFile(dir=dest.parent,prefix=".model-import-",delete=False) as out:
            temp=Path(out.name);os.fchmod(out.fileno(),0o600)
            with open_regular(source) as f:
                h=hashlib.sha256();count=0
                for chunk in iter(lambda:f.read(1024*1024),b""):
                    count+=len(chunk)
                    if count>size:raise ValueError("MODEL_SIZE_MISMATCH")
                    h.update(chunk);out.write(chunk)
                if count!=size or h.hexdigest()!=expected:raise ValueError("MODEL_SHA_OR_SIZE_MISMATCH")
            out.flush();os.fsync(out.fileno())
        # link never replaces a pre-existing target; fail closed on concurrent import.
        os.link(temp,dest,follow_symlinks=False)
        dirfd=os.open(dest.parent,os.O_DIRECTORY)
        try:os.fsync(dirfd)
        finally:os.close(dirfd)
        verify(dest,expected,size)
        return "IMPORTED"
    finally:
        if temp is not None:temp.unlink(missing_ok=True)

def main():
    p=argparse.ArgumentParser();p.add_argument("--dest",required=True,type=Path);p.add_argument("--source",type=Path);a=p.parse_args()
    try:
        if not a.dest.is_absolute():raise ValueError("MODEL_ABSOLUTE_PATH_REQUIRED")
        if a.dest.is_symlink() or a.dest.parent.is_symlink():raise ValueError("MODEL_DEST_SYMLINK")
        if a.dest.exists():
            verify(a.dest);status="REUSED"
        elif a.source is not None:status=install(a.source,a.dest)
        else:
            print("E_BOOTSTRAP_PRIVATE_MODEL_MISSING");return 2
    except (OSError,ValueError) as exc:
        # Do not print the source path, contents or unknown checkpoint digest.
        print("E_BOOTSTRAP_PRIVATE_MODEL_BLOCKED="+(str(exc) if isinstance(exc,ValueError) else type(exc).__name__))
        return 2
    print("E_BOOTSTRAP_PRIVATE_MODEL_"+status+" sha256="+EXPECTED_SHA)
    return 0

if __name__=="__main__":raise SystemExit(main())
