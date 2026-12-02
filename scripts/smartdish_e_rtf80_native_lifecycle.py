"""RTF04 native recorder child lifecycle, no motion or admission authority.
The binary must implement the OWNER receipt protocol; the RTF51 fixture
binary is not an owner implementation. Never silently fall back to Python.
"""
import json,os,re,signal,subprocess,time
from pathlib import Path
from smartdish_e_rtf80_product_spool import finalize
from smartdish_e_rtf80_manifest import compile_fixture

class NativeChild:
    def __init__(self, root, manifest, source, run, command, *, startup_timeout=10., shutdown_timeout=15., scope="OWNER_NATIVE_RAW_SPOOL_CANDIDATE"):
        if not re.fullmatch("[0-9a-f]{40}",source) or not isinstance(run,str) or not run:
            raise ValueError("NATIVE_LIFECYCLE_ID")
        if scope not in ("OWNER_NATIVE_RAW_SPOOL_CANDIDATE","RTF04_ISOLATED_PRODUCT_PROTOCOL","CI_OFF_NATIVE_RAW_SPOOL_CANDIDATE"):raise ValueError("NATIVE_SCOPE")
        self.scope=scope;self.rows=manifest;self.expected=sorted(x["original"] for x in compile_fixture(manifest))
        self.root=Path(root);self.source=source;self.run=run;self.command=tuple(command)
        if not self.command or not Path(self.command[0]).is_absolute() or not 0<startup_timeout<=30 or not 0<shutdown_timeout<=30:
            raise ValueError("NATIVE_LIFECYCLE_CONFIG")
        self.startup_timeout=startup_timeout;self.shutdown_timeout=shutdown_timeout
        self.proc=None;self.log=None;self.forced=False;self.signalled=False;self.ready=False;self.closed=False

    def start(self):
        if self.proc is not None or self.closed:raise RuntimeError("NATIVE_ALREADY_STARTED")
        self.root.mkdir(parents=True,exist_ok=False)
        self.log=(self.root/"native.log").open("xb")
        try:
            self.proc=subprocess.Popen(self.command,stdout=self.log,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL,
                                       close_fds=True)
            deadline=time.monotonic()+self.startup_timeout
            while time.monotonic()<deadline:
                if self.proc.poll() is not None:raise RuntimeError("NATIVE_EARLY_EXIT")
                try:r=json.loads((self.root/"ready.json").read_text())
                except (OSError,ValueError):time.sleep(.02);continue
                if r!=dict(scope=self.scope,source_sha=self.source,run_id=self.run,
                           topics=self.expected,motion_authorization="NONE"):
                    raise RuntimeError("NATIVE_READY_ID")
                self.ready=True;return r
            raise RuntimeError("NATIVE_READY_TIMEOUT")
        except BaseException:
            self._stop();raise

    def _stop(self):
        if self.closed:return
        self.closed=True
        try:
            if self.proc is not None:
                if self.proc.poll() is None:
                    try:self.proc.send_signal(signal.SIGINT);self.signalled=True
                    except ProcessLookupError:pass
                    try:self.proc.wait(timeout=self.shutdown_timeout)
                    except subprocess.TimeoutExpired:
                        self.forced=True;self.proc.kill();self.proc.wait(timeout=3)
                else:self.proc.wait(timeout=1)
        finally:
            if self.log is not None:self.log.close()

    def close(self):
        if self.closed:raise RuntimeError("NATIVE_ALREADY_CLOSED")
        early=self.proc is None or self.proc.poll() is not None
        self._stop()
        if not self.ready or early or not self.signalled:
            raise RuntimeError("NATIVE_LIFECYCLE_INCOMPLETE")
        return finalize(self.root,self.rows,self.source,self.run,child_exit=self.proc.returncode,forced=self.forced,scope=self.scope)
