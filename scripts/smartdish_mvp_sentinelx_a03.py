#!/usr/bin/env python3
"""Bounded delegated GUI OFF operator for explicit user-authorized A03 one-run OFF acceptance only."""
import os,sys,pty,select,time,subprocess,signal,errno,json,re
from pathlib import Path
def main():
    if len(sys.argv)!=3:raise SystemExit("usage: launcher PIN RUN")
    pin,run=sys.argv[1:]
    if not re.fullmatch("[0-9a-f]{40}",pin) or not re.fullmatch("[0-9]{8}T[0-9]{6}Z-[0-9]+",run):raise SystemExit("identity")
    root=Path(__file__).resolve().parents[1]
    if subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()!=pin:raise SystemExit("pin drift")
    if os.geteuid()==0 or os.uname().nodename.lower()!="desktop-edhhfag" or not os.environ.get("DISPLAY") or not os.environ.get("WSL_DISTRO_NAME") or "microsoft" not in Path("/proc/sys/kernel/osrelease").read_text().lower():raise SystemExit("host scope")
    from smartdish_mvp_off_acceptance_profile import release_row,require_operator,FLAG,PROFILE,DELEGATE_FLAG,DELEGATED_SCOPE
    state=Path.home()/".local/state/smartdish-rtf-stage-evidence"/("a03-"+run)
    env=os.environ.copy()
    for k in ("LIBGL_ALWAYS_SOFTWARE","LIBGL_ALWAYS_INDIRECT","MESA_LOADER_DRIVER_OVERRIDE","SMARTDISH_E_OWNER_CONSENT"):env.pop(k,None)
    env.update({FLAG:PROFILE,DELEGATE_FLAG:"1","SMARTDISH_E_SOURCE_SHA":pin,"SMARTDISH_E_OWNER_RELEASE_SHA":pin})
    released=release_row(root,pin)
    require_operator(released,env,run)
    declared=PROFILE
    state.mkdir(parents=True,exist_ok=False)
    pid,fd=pty.fork()
    if pid==0:os.execve("/bin/bash",["bash",str(root/"scripts/smartdish_e_product_owner_once.sh"),"--off-test"],env)
    prompt="실행 승인 대기: YES-E-OFF-TEST-GO 를 입력하고 Enter를 누르십시오.".encode()
    delegated=b"E_SENTINELX_A03_DELEGATED_TTY"
    buf=b"";sent=False;mark=False;deadline=time.monotonic()+1080;rc=125
    print("A03_STARTED",pin,run,str(state),flush=True)
    with (state/"terminal.log").open("wb") as log:
        try:
            while time.monotonic()<deadline:
                if select.select([fd],[],[],1)[0]:
                    try:b=os.read(fd,65536)
                    except OSError as e:
                        if e.errno==errno.EIO:break
                        raise
                    if not b:break
                    log.write(b);log.flush()
                    buf=(buf+b)[-16384:]
                    if delegated in buf:mark=True
                    if not sent and mark and prompt in buf:
                        os.write(fd,b"YES-E-OFF-TEST-GO\n");sent=True
                        (state/"delegated_consent.json").write_text(json.dumps(dict(scope="SENTINELX_A03_OWNER_AUTHORIZED",execution_profile=declared,source_sha=pin,run_id=run,entered=True,owner_acceptance="HOLD"))+"\n")
                        print("A03_DELEGATED_CONSENT_ENTERED",flush=True)
            else:raise TimeoutError("A03_OPERATOR_WALL")
            _,status=os.waitpid(pid,0);rc=os.waitstatus_to_exitcode(status)
        except BaseException:
            try:os.kill(pid,signal.SIGTERM)
            except ProcessLookupError:pass
            # The runner's existing trap/supervisor own exact session cleanup.
            _,status=os.waitpid(pid,0)
            raise
        finally:
            os.close(fd)
            (state/"terminal_receipt.json").write_text(json.dumps(dict(source_sha=pin,run_id=run,exit_code=rc,consent_entered=sent,owner_acceptance="HOLD"))+"\n")
    print("A03_TERMINAL",rc,"consent",sent,flush=True)
    return rc if sent or rc else 125
if __name__=="__main__":sys.exit(main())
