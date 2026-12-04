#!/usr/bin/env python3
"""Bounded delegated GUI OFF operator for authorized MVP ECM diagnostic only."""
import os,sys,pty,select,time,subprocess,signal,errno,json,re
from pathlib import Path
def main():
    if len(sys.argv)!=3:raise SystemExit("usage: launcher PIN RUN")
    pin,run=sys.argv[1:]
    if not re.fullmatch("[0-9a-f]{40}",pin) or not re.fullmatch("[0-9]{8}T[0-9]{6}Z-[0-9]+",run):raise SystemExit("identity")
    root=Path(__file__).resolve().parents[1]
    if subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()!=pin:raise SystemExit("pin drift")
    if os.geteuid()==0 or os.uname().nodename.lower()!="desktop-edhhfag" or not os.environ.get("DISPLAY") or not os.environ.get("WSL_DISTRO_NAME") or "microsoft" not in Path("/proc/sys/kernel/osrelease").read_text().lower():raise SystemExit("host scope")
    state=Path.home()/".local/state/smartdish-rtf-stage-evidence"/("mvp-ecm-"+run)
    env=os.environ.copy()
    for k in ("LIBGL_ALWAYS_SOFTWARE","LIBGL_ALWAYS_INDIRECT","MESA_LOADER_DRIVER_OVERRIDE","SMARTDISH_E_ARCH_CONTACT_NATIVE","SMARTDISH_E_RTF04_CI_NATIVE_RECORDER","SMARTDISH_E_OWNER_CONSENT"):env.pop(k,None)
    env.update(GALLIUM_DRIVER="d3d12",MESA_D3D12_DEFAULT_ADAPTER_NAME="NVIDIA",SMARTDISH_E_EXPECT_GPU="NVIDIA",SMARTDISH_E_SOURCE_SHA=pin,SMARTDISH_E_OWNER_RELEASE_SHA=pin,SMARTDISH_E_DIAGNOSTIC_RUN_ID=run,SMARTDISH_E_MVP_OWNER_ECM_DIAG="1",SMARTDISH_E_SENTINELX_OFF_PROFILE="MVP_ECM_DIAG",SMARTDISH_E_SENTINELX_DEV_OFF="1")
    from smartdish_mvp_owner_ecm_diag import release,selected,RELEASE,BASE,INTEGRATED,OPT_FLAGS
    raw_release=json.loads((root/RELEASE).read_text())
    declared=raw_release.get("sentinelx_profile")
    from smartdish_mvp_i3_live_route import FLAG as ROUTE_FLAG
    if raw_release.get("i3_route") is not None:env[ROUTE_FLAG]="1"
    elif ROUTE_FLAG in env:raise RuntimeError("MVP_I3_ROUTE_FLAG_RELEASE")
    if declared not in (BASE,INTEGRATED):raise RuntimeError("MVP_ECM_RELEASE_PROFILE")
    env["SMARTDISH_E_SENTINELX_OFF_PROFILE"]=declared
    if declared==INTEGRATED:env.update(OPT_FLAGS)
    selected(env)
    os.environ.update({k:env[k] for k in ("SMARTDISH_E_MVP_OWNER_ECM_DIAG","SMARTDISH_E_SENTINELX_OFF_PROFILE","SMARTDISH_E_SENTINELX_DEV_OFF","SMARTDISH_E_DIAGNOSTIC_RUN_ID",ROUTE_FLAG,*OPT_FLAGS) if k in env})
    released=release(root,pin)
    if released.get("ecm_comparison") is not None:
        from smartdish_mvp_ecm_ab import pair,require_previous_terminal
        first=pair(released)["A_ON"]
        prev=state.parent/("mvp-ecm-"+first)/"terminal_receipt.json"
        archive=Path.home()/".local/state/smartdish-e-product"/pin/"runs"/first/"a04-live.tar.gz"
        require_previous_terminal(released,pin,run,json.loads(prev.read_text()) if prev.is_file() else None,
                                  archive.is_file() and archive.with_name(archive.name+".sha256").is_file())
    state.mkdir(parents=True,exist_ok=False)
    pid,fd=pty.fork()
    if pid==0:os.execve("/bin/bash",["bash",str(root/"scripts/smartdish_e_product_owner_once.sh"),"--off-test"],env)
    prompt="실행 승인 대기: YES-E-OFF-TEST-GO 를 입력하고 Enter를 누르십시오.".encode()
    delegated=b"E_SENTINELX_DEV_OFF_DELEGATED_TTY"
    buf=b"";sent=False;mark=False;deadline=time.monotonic()+1080;rc=125
    print("MVP_ECM_STARTED",pin,run,str(state),flush=True)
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
                        (state/"delegated_consent.json").write_text(json.dumps(dict(scope="SENTINELX_DEV_OFF",execution_profile=declared,source_sha=pin,run_id=run,entered=True,owner_acceptance="HOLD"))+"\n")
                        print("MVP_ECM_DELEGATED_CONSENT_ENTERED",flush=True)
            else:raise TimeoutError("MVP_ECM_OPERATOR_WALL")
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
    print("MVP_ECM_TERMINAL",rc,"consent",sent,flush=True)
    return rc if sent or rc else 125
if __name__=="__main__":sys.exit(main())
