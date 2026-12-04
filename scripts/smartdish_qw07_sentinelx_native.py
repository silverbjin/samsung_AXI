#!/usr/bin/env python3
"""Bounded delegated GUI OFF operator for authorized QW03-05 candidate only."""
import os,sys,pty,select,time,subprocess,signal,errno,json,re
from pathlib import Path
def main():
    if len(sys.argv)!=3:raise SystemExit("usage: launcher PIN RUN")
    pin,run=sys.argv[1:]
    if not re.fullmatch("[0-9a-f]{40}",pin) or not re.fullmatch("[0-9]{8}T[0-9]{6}Z-[0-9]+",run):raise SystemExit("identity")
    root=Path(__file__).resolve().parents[1]
    if subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()!=pin:raise SystemExit("pin drift")
    if os.geteuid()==0 or os.uname().nodename.lower()!="desktop-edhhfag" or not os.environ.get("DISPLAY") or not os.environ.get("WSL_DISTRO_NAME") or "microsoft" not in Path("/proc/sys/kernel/osrelease").read_text().lower():raise SystemExit("host scope")
    from smartdish_mvp_i3_live_no_goal import requested,check_release,RELEASE,LEDGER
    from smartdish_mvp_i3_live_admission import prepare
    i3=requested(os.environ)
    if i3:
        if subprocess.check_output(["git","-C",str(root),"status","--porcelain","--untracked-files=no"],text=True).strip():raise RuntimeError("MVP_I3_DIRTY_PIN")
        parent=subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD^"],text=True).strip()
        diff=set(subprocess.check_output(["git","-C",str(root),"diff","--name-only","HEAD^","HEAD"],text=True).splitlines())
        if not diff<={RELEASE,LEDGER}:raise RuntimeError("MVP_I3_RELEASE_DIFF")
        check_release(json.loads((root/RELEASE).read_bytes()),json.loads((root/LEDGER).read_bytes()),prepare(root),pin,run,parent)
    state=Path.home()/".local/state/smartdish-rtf-stage-evidence"/(("mvp-i3-stationary-" if i3 else "qw07-native-")+run)
    state.mkdir(parents=True,exist_ok=False)
    env=os.environ.copy()
    for k in ("LIBGL_ALWAYS_SOFTWARE","LIBGL_ALWAYS_INDIRECT","MESA_LOADER_DRIVER_OVERRIDE","SMARTDISH_E_ARCH_CONTACT_NATIVE","SMARTDISH_E_RTF04_CI_NATIVE_RECORDER","SMARTDISH_E_OWNER_CONSENT"):env.pop(k,None)
    env.update(GALLIUM_DRIVER="d3d12",MESA_D3D12_DEFAULT_ADAPTER_NAME="NVIDIA",SMARTDISH_E_EXPECT_GPU="NVIDIA",SMARTDISH_E_SOURCE_SHA=pin,SMARTDISH_E_OWNER_RELEASE_SHA=pin,SMARTDISH_E_DIAGNOSTIC_RUN_ID=run,SMARTDISH_E_RTF80_OWNER_NATIVE_CONTACT="1",SMARTDISH_E_SENTINELX_OFF_PROFILE="QW03_05_NATIVE",SMARTDISH_E_QW02_RVIZ_FPS="10",SMARTDISH_E_RTF80_OWNER_NATIVE_RECORDER="1",SMARTDISH_E_RTF05_OFFLINE_TF="1",SMARTDISH_E_RTF06_TF_INGRESS="1",SMARTDISH_E_RTF07_PASSIVE_RVIZ="1",SMARTDISH_E_SENTINELX_DEV_OFF="1")
    pid,fd=pty.fork()
    if pid==0:os.execve("/bin/bash",["bash",str(root/"scripts/smartdish_e_product_owner_once.sh"),"--off-test"],env)
    prompt="실행 승인 대기: YES-E-OFF-TEST-GO 를 입력하고 Enter를 누르십시오.".encode()
    delegated=b"E_SENTINELX_DEV_OFF_DELEGATED_TTY"
    buf=b"";sent=False;mark=False;deadline=time.monotonic()+(1080 if i3 else 3000);rc=125
    print("QW07_STARTED",pin,run,str(state),flush=True)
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
                        (state/"delegated_consent.json").write_text(json.dumps(dict(scope="SENTINELX_DEV_OFF",execution_profile="QW03_05_NATIVE",source_sha=pin,run_id=run,entered=True,owner_acceptance="HOLD"))+"\n")
                        print("QW07_DELEGATED_CONSENT_ENTERED",flush=True)
            else:raise TimeoutError("QW07_OPERATOR_WALL")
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
    print("QW07_TERMINAL",rc,"consent",sent,flush=True)
    return rc if sent or rc else 125
if __name__=="__main__":sys.exit(main())
