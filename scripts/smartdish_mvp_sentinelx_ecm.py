#!/usr/bin/env python3
"""Bounded delegated GUI OFF operator for authorized MVP ECM diagnostic only."""
import os,sys,pty,select,time,subprocess,signal,errno,json,re
from pathlib import Path

def host_sample(pin,run):
    def read(path):
        try:return path.read_text().strip()
        except OSError:return None
    at=time.monotonic_ns()
    thermals={p.name:{"type":read(p/"type"),"millideg_c":read(p/"temp")}
              for p in Path("/sys/class/thermal").glob("thermal_zone*")}
    cpu_frequencies={p.parent.parent.name:read(p)
                     for p in Path("/sys/devices/system/cpu").glob("cpu*/cpufreq/scaling_cur_freq")}
    residual=[]
    for p in Path("/proc").glob("[0-9]*/comm"):
        comm=read(p)
        if comm in {"ruby","gz","gz-sim","controller_serv","parameter_bridg","rviz2"}:
            residual.append(dict(pid=int(p.parent.name),comm=comm))
    try:
        p=subprocess.run(["/usr/lib/wsl/lib/nvidia-smi",
                          "--query-gpu=name,utilization.gpu,temperature.gpu,clocks.current.graphics,clocks.current.sm",
                          "--format=csv,noheader,nounits"],text=True,capture_output=True,timeout=3)
        gpu=p.stdout.strip() if p.returncode==0 else None
    except (OSError,subprocess.TimeoutExpired):gpu=None
    return dict(scope="PRE_ARM_READ_ONLY_HOST_SAMPLE",source_sha=pin,run_id=run,
                utc_ns=time.time_ns(),start_steady_ns=at,end_steady_ns=time.monotonic_ns(),
                boot_id=read(Path("/proc/sys/kernel/random/boot_id")),
                kernel=read(Path("/proc/sys/kernel/osrelease")),loadavg=read(Path("/proc/loadavg")),
                thermal_zones=thermals,cpu_khz=cpu_frequencies,
                gpu_csv_name_percent_c_graphics_mhz_sm_mhz=gpu,residual_processes=residual)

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
    from smartdish_mvp_ecm_ab import REVERSE_SCHEDSTAT,SCHEDSTAT_FLAG,previous_run,require_previous_terminal
    contract=json.loads((root/RELEASE).read_text())
    declared=contract.get("sentinelx_profile")
    if declared not in (BASE,INTEGRATED):raise RuntimeError("MVP_ECM_RELEASE_PROFILE")
    env["SMARTDISH_E_SENTINELX_OFF_PROFILE"]=declared
    if declared==INTEGRATED:env.update(OPT_FLAGS)
    env.pop(SCHEDSTAT_FLAG,None)
    if contract.get("local_runtime")==REVERSE_SCHEDSTAT:env[SCHEDSTAT_FLAG]="1"
    selected(env)
    os.environ.pop(SCHEDSTAT_FLAG,None)
    os.environ.update({k:env[k] for k in ("SMARTDISH_E_MVP_OWNER_ECM_DIAG","SMARTDISH_E_SENTINELX_OFF_PROFILE",
                      "SMARTDISH_E_SENTINELX_DEV_OFF","SMARTDISH_E_DIAGNOSTIC_RUN_ID",SCHEDSTAT_FLAG,*OPT_FLAGS) if k in env})
    released=release(root,pin)
    first=previous_run(released,run)
    if first is not None:
        prev=state.parent/("mvp-ecm-"+first)/"terminal_receipt.json"
        archive=Path.home()/".local/state/smartdish-e-product"/pin/"runs"/first/"a04-live.tar.gz"
        require_previous_terminal(released,pin,run,json.loads(prev.read_text()) if prev.is_file() else None,
                                  archive.is_file() and archive.with_name(archive.name+".sha256").is_file())
    state.mkdir(parents=True,exist_ok=False)
    if SCHEDSTAT_FLAG in env:
        sample=host_sample(pin,run)
        (state/"pre_arm_host.json").write_text(json.dumps(sample,indent=2)+"\n")
        if sample["residual_processes"]:raise RuntimeError("MVP_ECM_RESIDUAL_PROCESSES")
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
