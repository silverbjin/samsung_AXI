#!/usr/bin/env bash
# SmartDish E: read-only host audit + OPTIONAL single synthetic mission, no install or global changes.
set -Eeuo pipefail
umask 077
unset PYTHONOPTIMIZE
PIN=fde75feff41b8ca6c8a985073e8c9b977d7999af
FEATURE=e2afd5200e4addf3517e349394570dfd2964b2c3
RUNNER_BLOB=73fa9b1255fd99f8710756a8b884f8539e384495
MODE=${1:---system}
[[ $# -le 1 && "$MODE" =~ ^--(system|mission)$ ]] || { echo 'Usage: bash smartdish_e_wsl2_reaudit.sh [--system|--mission]'; exit 2; }
SECONDS_BASE=${SMARTDISH_AUDIT_BASELINE_SECONDS:-90}
[[ "$SECONDS_BASE" =~ ^[0-9]+$ ]] && ((10#$SECONDS_BASE >= 30 && 10#$SECONDS_BASE <= 300)) || { echo 'Baseline duration must be 30..300 seconds'; exit 2; }
RUN="$(date -u +%Y%m%dT%H%M%SZ)-$$"
BASE="$HOME/.local/state/smartdish-e-reaudit"
OUT="$BASE/$RUN"
mkdir -p "$BASE"; mkdir "$OUT"
STAGE=INIT; MISSION_RC=NOT_RUN; SAMPLE_PID=; STOP="$OUT/stop.sample"; ARCHIVE="$OUT.tar.gz"
finish() {
  local rc=$? src sum a_rc=0
  trap - EXIT; trap '' INT TERM; set +e
  if [[ -n "$SAMPLE_PID" ]]; then touch "$STOP"; wait "$SAMPLE_PID"; printf '%s\n' "$?" > "$OUT/mission_sampler_exit.txt"; fi
  # Use only exact synthetic run path, never a previous run or private checkpoint.
  if [[ "$MODE" == --mission ]]; then
    src="$HOME/.local/state/smartdish-e-product/$PIN/runs/$RUN/a04-live.tar.gz"
    if [[ -f "$src" && ! -L "$src" && -f "$src.sha256" && ! -L "$src.sha256" ]]; then
      /usr/bin/python3 "$OUT/probe.py" verify "$src" "$PIN" "$RUN" > "$OUT/owner_archive_verification.json" 2>&1
      if [[ $? == 0 ]]; then mkdir "$OUT/owner"; cp -- "$src" "$OUT/owner/a04-live.tar.gz"; (cd "$OUT/owner" && sha256sum a04-live.tar.gz > a04-live.tar.gz.sha256)
        for f in qa_console.log qa/e_independent_qa.json; do
          if [[ -f "${src%/*}/$f" && ! -L "${src%/*}/$f" ]]; then cp -- "${src%/*}/$f" "$OUT/owner/$(basename "$f")"; fi
        done
      else echo OWNER_ARCHIVE_NOT_VERIFIED > "$OUT/owner_archive_status.txt"; fi
    else echo NO_EXACT_OWNER_ARCHIVE > "$OUT/owner_archive_status.txt"; fi
  fi
  printf 'run_id=%s\nsource_pin=%s\nphysical_ci_feature_pin=%s\nmode=%s\nstage=%s\nwrapper_exit=%s\nmission_exit=%s\nverdict=DIAGNOSTIC_REVIEW_REQUIRED\n' "$RUN" "$PIN" "$FEATURE" "$MODE" "$STAGE" "$rc" "$MISSION_RC" > "$OUT/receipt.txt"
  if [[ -f "$OUT/probe.py" ]]; then /usr/bin/python3 "$OUT/probe.py" summary "$OUT" > "$OUT/summary.json" 2> "$OUT/summary_error.log"; fi
  rm -f -- "$STOP"
  (cd "$OUT" && find . -type f ! -name SHA256SUMS -print0 | LC_ALL=C sort -z | xargs -0 -r sha256sum > SHA256SUMS) || a_rc=2
  if (( a_rc == 0 )); then tar -C "$BASE" -czf "$ARCHIVE.tmp" "$RUN" && mv "$ARCHIVE.tmp" "$ARCHIVE" && (cd "$BASE" && sha256sum "$RUN.tar.gz" > "$RUN.tar.gz.sha256") || a_rc=2; fi
  if (( a_rc == 0 )); then printf '\nE_WSL2_REAUDIT_ARCHIVE=%s\nE_WSL2_REAUDIT_SHA256=%s.sha256\n' "$ARCHIVE" "$ARCHIVE"; cat "$ARCHIVE.sha256"; else echo E_WSL2_REAUDIT_ARCHIVE_FAILED >&2; fi
  echo E_WSL2_REAUDIT_REVIEW_REQUIRED
  (( a_rc == 0 )) || exit "$a_rc"
  exit "$rc"
}
trap finish EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
printf '%s\n' "$PIN" > "$OUT/source_sha.txt"
sha256sum "${BASH_SOURCE[0]}" > "$OUT/wrapper.sha256"
# No sudo, WSL shutdown, package install, renderer change, or system time modification.
[[ -n "${WSL_DISTRO_NAME:-}" && -z "${GITHUB_ACTIONS:-}" && "${CI:-}" != true ]] && grep -qi microsoft /proc/sys/kernel/osrelease || { echo E_WSL2_REQUIRED; exit 2; }
. /etc/os-release
[[ "$ID" == ubuntu && "$VERSION_ID" == 24.04 ]] || { echo E_UBUNTU_2404_REQUIRED; exit 2; }
[[ "$(realpath -m "$OUT")" != /mnt/* ]] || { echo E_EXT4_EVIDENCE_REQUIRED; exit 2; }
# Capture commands independently: failure is evidence, not a product fault.
probe() { local name=$1 rc=0; shift; { printf 'command=%q ' "$@"; printf '\n'; timeout 20s "$@" || rc=$?; printf '\nprobe_exit=%s\n' "$rc"; } > "$OUT/$name.txt" 2>&1; }
snapshot() {
  local p=$1
  probe "${p}_uname" uname -a
  probe "${p}_lscpu" lscpu
  probe "${p}_memory" free -h
  probe "${p}_disk" df -hT "$HOME"
  probe "${p}_time" timedatectl status
  probe "${p}_clocksource" cat /sys/devices/system/clocksource/clocksource0/current_clocksource
  probe "${p}_processes" ps -eo pid,ppid,comm,pcpu,pmem,nlwp,stat --sort=-pcpu
  probe "${p}_renderer" glxinfo -B
  probe "${p}_gpu" nvidia-smi --query-gpu=name,driver_version,memory.total,memory.used,utilization.gpu --format=csv
  probe "${p}_wsl" wsl.exe --version
  probe "${p}_gz_versions" gz sim --versions
  if [[ -f /opt/ros/jazzy/setup.bash ]]; then
    probe "${p}_ros_python" bash -c 'unset AMENT_PREFIX_PATH COLCON_PREFIX_PATH CMAKE_PREFIX_PATH PYTHONPATH LD_LIBRARY_PATH PYTHONHOME; source /opt/ros/jazzy/setup.bash; PYTHONNOUSERSITE=1 /usr/bin/python3 -c "import sys,rclpy,numpy,scipy,PIL,tkinter; print(sys.executable,sys.version); print(rclpy.__file__,numpy.__version__,scipy.__version__,PIL.__version__)" || exit 2; for pkg in ros_gz_sim ros_gz_bridge nav2_bringup; do ros2 pkg prefix "$pkg" || exit 2; done'
  fi
  if [[ -x "$HOME/.venvs/smartdish-c-v1-py312-cpu/bin/python" ]]; then
    probe "${p}_c_runtime" env -u PYTHONPATH -u PYTHONHOME PYTHONNOUSERSITE=1 "$HOME/.venvs/smartdish-c-v1-py312-cpu/bin/python" -c 'import sys,torch,torchvision,numpy,PIL; print(sys.executable,sys.version); print("torch",torch.__version__,"torchvision",torchvision.__version__,"numpy",numpy.__version__,"Pillow",PIL.__version__); print("torch_build_cuda",torch.version.cuda)'
  fi
  probe "${p}_packages" dpkg-query -W '-f=${binary:Package}\t${Version}\n' 'ros-jazzy-*' 'gz-*' 'mesa-*' 'libgl*' 'python3.12*'
  { for k in WSL_DISTRO_NAME DISPLAY WAYLAND_DISPLAY GALLIUM_DRIVER MESA_D3D12_DEFAULT_ADAPTER_NAME LIBGL_ALWAYS_SOFTWARE LIBGL_ALWAYS_INDIRECT MESA_LOADER_DRIVER_OVERRIDE LP_NUM_THREADS RMW_IMPLEMENTATION ROS_DISTRO ROS_DOMAIN_ID; do printf '%s=%s\n' "$k" "${!k-}"; done; [[ -c /dev/dxg ]] && echo dxg=present || echo dxg=missing; } > "$OUT/${p}_selected_env.txt"
  probe "${p}_windows_config" powershell.exe -NoProfile -NonInteractive -Command '$ErrorActionPreference="SilentlyContinue"; Get-CimInstance Win32_Processor | Select-Object Name,NumberOfCores,NumberOfLogicalProcessors | Format-List; Get-CimInstance Win32_VideoController | Select-Object Name,DriverVersion | Format-List; Get-CimInstance Win32_ComputerSystem | Select-Object TotalPhysicalMemory | Format-List; $p=Join-Path $env:USERPROFILE ".wslconfig"; if(Test-Path $p){Get-Content $p | Where-Object {$_ -match "^\s*\[(wsl2|experimental)\]\s*$|^\s*(memory|processors|swap|gpuSupport|guiApplications|autoMemoryReclaim|nestedVirtualization|vmIdleTimeout)\s*="}}; w32tm /query /status'
}
cat > "$OUT/probe.py" <<'PY'
import hashlib,json,math,os,statistics,subprocess,sys,tarfile,threading,time
from pathlib import Path,PurePosixPath

def dump(f,d):
    f.write(json.dumps(d,ensure_ascii=False,allow_nan=False,separators=(',',':'))+'\n');f.flush()
def read(p):
    try:return Path(p).read_text().strip()
    except OSError:return None

def win_time(f,stop):
    while not stop.is_set():
        m0=time.monotonic_ns();r0=time.time_ns()
        try:
            p=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command','[DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds()'],capture_output=True,timeout=5)
            val=p.stdout.decode(errors='replace').replace('\x00','').strip()
            utc_ms=int(val) if p.returncode==0 else None
            error=None if utc_ms is not None else 'WINDOWS_TIME_COMMAND_FAILED'
        except (OSError,ValueError,subprocess.TimeoutExpired) as e:utc_ms=None;error=type(e).__name__
        dump(f,dict(mono_before_ns=m0,mono_after_ns=time.monotonic_ns(),linux_real_before_ns=r0,linux_real_after_ns=time.time_ns(),windows_utc_ms=utc_ms,error=error))
        stop.wait(10)

def owner_identity(pin,run):
    # Only a process bearing the precise owner CLI identity; do not record other argv/env.
    for p in Path('/proc').iterdir():
        if not p.name.isdigit():continue
        try:
            a=(p/'cmdline').read_bytes().decode(errors='replace').split('\0')
            if not any(Path(x).name=='smartdish_e_product_owner.py' for x in a):continue
            if a[a.index('--pin')+1]!=pin or a[a.index('--run-id')+1]!=run:continue
            env=dict(x.split('=',1) for x in (p/'environ').read_bytes().decode(errors='replace').split('\0') if '=' in x)
            if env.get('GZ_PARTITION')!='smartdish_a04_owner_'+run:continue
            domain=int(env['ROS_DOMAIN_ID'])
            if not 80<=domain<180:continue
            return int(p.name),domain
        except (OSError,ValueError,KeyError,IndexError):continue
    return None

def dds(root,pin,run,stop):
    with (root/'dds_status.jsonl').open('x') as st:
        try:
            found=None
            while not stop.is_set() and found is None:
                found=owner_identity(pin,run)
                if found is None:stop.wait(.5)
            if found is None:dump(st,dict(status='OWNER_NOT_OBSERVED'));return
            pid,domain=found
            import rclpy
            from rclpy.qos import qos_profile_sensor_data
            from rosgraph_msgs.msg import Clock
            from nav_msgs.msg import Odometry
            from sensor_msgs.msg import LaserScan
            from rclpy.signals import SignalHandlerOptions
            rclpy.init(args=[],domain_id=domain,signal_handler_options=SignalHandlerOptions.NO)
            node=rclpy.create_node('smartdish_reaudit_read_only')
            dump(st,dict(status='ATTACHED_READ_ONLY',pid=pid,domain=domain,mono_ns=time.monotonic_ns(),source_pin=pin,run_id=run))
            with (root/'independent_dds.jsonl').open('x',buffering=65536) as f:
                def on(kind,m):
                    h=m.clock if kind=='clock' else m.header.stamp
                    row=dict(topic=kind,steady_ns=time.monotonic_ns(),sim_ns=h.sec*10**9+h.nanosec)
                    if kind=='odom':row.update(vx=m.twist.twist.linear.x,wz=m.twist.twist.angular.z)
                    # DDS callback receipt time is not publisher send time.
                    if all(not isinstance(v,float) or math.isfinite(v) for v in row.values()):f.write(json.dumps(row,separators=(',',':'),allow_nan=False)+'\n')
                subs=[node.create_subscription(Clock,'/clock',lambda m:on('clock',m),qos_profile_sensor_data),node.create_subscription(Odometry,'/odom',lambda m:on('odom',m),qos_profile_sensor_data),node.create_subscription(LaserScan,'/scan',lambda m:on('scan',m),qos_profile_sensor_data)]
                try:
                    while not stop.is_set():rclpy.spin_once(node,timeout_sec=.1)
                finally:
                    node.destroy_node();rclpy.shutdown()
            dump(st,dict(status='STOPPED',mono_ns=time.monotonic_ns()))
        except Exception as e:dump(st,dict(status='OBSERVER_UNAVAILABLE',error=type(e).__name__,message=str(e)[:400]))

def sample(root,label,duration,pin,run,marker):
    root=Path(root); stop=threading.Event(); t0=time.monotonic(); deadline=t0+duration if duration else None
    with (root/(label+'_windows_clock.jsonl')).open('x') as wf,(root/(label+'_clock_resource.jsonl')).open('x') as f:
        # Cross-OS process launches are limited to baseline; avoid injecting this load into the mission.
        wt=None
        if label=='baseline':wt=threading.Thread(target=win_time,args=(wf,stop),daemon=True);wt.start()
        dt=None
        if label=='mission':dt=threading.Thread(target=dds,args=(root,pin,run,stop),daemon=True);dt.start()
        try:
            next_at=t0
            while not Path(marker).exists() and (deadline is None or time.monotonic()<deadline):
                row=dict(steady_ns=time.monotonic_ns(),raw_ns=time.clock_gettime_ns(time.CLOCK_MONOTONIC_RAW),boot_ns=time.clock_gettime_ns(time.CLOCK_BOOTTIME),real_ns=time.time_ns(),affinity=sorted(os.sched_getaffinity(0)),cpu_pressure=read('/proc/pressure/cpu'),io_pressure=read('/proc/pressure/io'),memory_pressure=read('/proc/pressure/memory'),cpu_stat=read('/sys/fs/cgroup/cpu.stat'),cpu_max=read('/sys/fs/cgroup/cpu.max'),cpu_ticks=(read('/proc/stat') or '').splitlines()[0],loadavg=read('/proc/loadavg'))
                dump(f,row);next_at+=.2; delay=next_at-time.monotonic()
                if delay<=0:next_at=time.monotonic();delay=0
                stop.wait(delay)
        finally:
            stop.set()
            if wt:wt.join(7)
            if dt:dt.join(5)
            if (wt and wt.is_alive()) or (dt and dt.is_alive()):raise RuntimeError('SAMPLER_JOIN_UNPROVEN')

def digest(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def verify(path,pin,run):
    path=Path(path);sha=digest(path);assert sha==Path(str(path)+'.sha256').read_text().split()[0],'OUTER_HASH'
    actual={};indexed={};receipt={};seen=set();total=0;source=None
    with tarfile.open(path,'r:gz') as t:
        for m in t:
            n=m.name.removeprefix('./'); parts=PurePosixPath(n).parts
            assert parts and parts[0]=='a04_live' and '..' not in parts and n not in seen and (m.isfile() or m.isdir()) and not m.issparse(),'UNSAFE_MEMBER';seen.add(n)
            assert not any(x.lower() in ('weights','datasets','dataset','test4','.env','credentials','token.json') for x in parts) and PurePosixPath(n).suffix.lower() not in ('.pt','.pth','.ckpt','.onnx','.safetensors'),'PRIVATE_MEMBER'
            if not m.isfile():continue
            total+=m.size;assert total<=1_000_000_000 and len(seen)<=4000,'ARCHIVE_LIMIT'
            rel=n.removeprefix('a04_live/')
            with t.extractfile(m) as f:
                if rel=='SHA256SUMS':
                    assert m.size<=1024*1024,'INDEX_SIZE'
                    for line in f.read().decode().splitlines():
                        h,k=line.split('  ',1);k=k.removeprefix('./');assert k not in indexed;indexed[k]=h
                elif rel=='runner_receipt.txt':
                    assert m.size<=65536,'RECEIPT_SIZE'
                    b=f.read()
                    for line in b.decode().splitlines():
                        if '=' in line:
                            k,v=line.split('=',1);assert k not in receipt,'DUPLICATE_RECEIPT_KEY';receipt[k]=v
                    actual[rel]=hashlib.sha256(b).hexdigest()
                elif rel=='source_sha.txt':
                    assert m.size<=128,'SOURCE_SIZE'
                    b=f.read();source=b.decode().strip();actual[rel]=hashlib.sha256(b).hexdigest()
                else:actual[rel]=hashlib.file_digest(f,'sha256').hexdigest()
    assert indexed and actual==indexed,'INTERNAL_HASH'
    assert source==pin and receipt.get('source_sha')==pin and receipt.get('run_id')==run and receipt.get('mode')=='--integration-test','WRONG_RUN_OR_MODE'
    print(json.dumps(dict(sha256=sha,files=len(actual),receipt=receipt,verdict='ARCHIVE_INTEGRITY_ONLY'),indent=2))

def readrows(path):
    if not path.exists():return []
    return [json.loads(s) for s in path.read_text().splitlines() if s.strip()]
def stats(xs):
    if not xs:return None
    xs=sorted(xs);return dict(n=len(xs),min=xs[0],median=statistics.median(xs),p95=xs[math.ceil(.95*len(xs))-1],p99=xs[math.ceil(.99*len(xs))-1],max=xs[-1])
def summary(root):
    root=Path(root);out={'scope':'DIAGNOSTICS_ONLY_NOT_PRODUCT_PASS','units':'milliseconds unless noted','clock':{},'windows':{},'dds':{},'note':'Host/observer sampling gaps and wall-clock differences are descriptive; not release gates.'}
    for label in ('baseline','mission'):
        a=readrows(root/(label+'_clock_resource.jsonl'))
        if len(a)>1:
            dif=lambda x,k:(x[1][k]-x[0][k])/1e6
            pairs=list(zip(a,a[1:]));out['clock'][label]=dict(samples=len(a),sampling_gap_ms=stats([dif(x,'steady_ns') for x in pairs]),real_minus_steady_increment_ms=stats([dif(x,'real_ns')-dif(x,'steady_ns') for x in pairs]),steady_minus_raw_increment_ms=stats([dif(x,'steady_ns')-dif(x,'raw_ns') for x in pairs]),boottime_minus_steady_increment_ms=stats([dif(x,'boot_ns')-dif(x,'steady_ns') for x in pairs]))
        b=[x for x in readrows(root/(label+'_windows_clock.jsonl')) if x['windows_utc_ms'] is not None]
        out['windows'][label]=dict(samples=len(b),bracket_ms=stats([(x['mono_after_ns']-x['mono_before_ns'])/1e6 for x in b]),utc_offset_midpoint_ms=stats([x['windows_utc_ms']-(x['linux_real_before_ns']+x['linux_real_after_ns'])/2e6 for x in b]))
    a=readrows(root/'independent_dds.jsonl')
    for topic in ('clock','odom','scan'):
        b=[x for x in a if x['topic']==topic];g=[(v['steady_ns']-u['steady_ns'])/1e6 for u,v in zip(b,b[1:])];s=[v['sim_ns']-u['sim_ns'] for u,v in zip(b,b[1:])];out['dds'][topic]=dict(samples=len(b),receive_gap_ms=stats(g),gaps_over_300ms=sum(x>300 for x in g),negative_sim_deltas=sum(x<0 for x in s),duplicate_sim_deltas=sum(x==0 for x in s),whole_observation_sim_to_steady_ratio=(b[-1]['sim_ns']-b[0]['sim_ns'])/(b[-1]['steady_ns']-b[0]['steady_ns']) if len(b)>1 and b[-1]['steady_ns']>b[0]['steady_ns'] else None)
    print(json.dumps(out,indent=2,allow_nan=False))
if __name__=='__main__':
    cmd,*args=sys.argv[1:]
    if cmd=='sample':sample(args[0],args[1],int(args[2]),*args[3:])
    elif cmd=='verify':verify(*args)
    elif cmd=='summary':summary(*args)
    else:raise ValueError('BAD_MODE')
PY
STAGE=HOST_SNAPSHOT
snapshot before
STAGE=BASELINE
printf 'E_WSL2_REAUDIT_BASELINE_SECONDS=%s (measurement window only)\n' "$SECONDS_BASE"
/usr/bin/python3 "$OUT/probe.py" sample "$OUT" baseline "$((10#$SECONDS_BASE))" "$PIN" "$RUN" "$STOP"
if [[ "$MODE" == --system ]]; then STAGE=SYSTEM_COLLECTED; exit 0; fi
STAGE=MISSION_PREFLIGHT
[[ -t 0 && -n "${DISPLAY:-}" ]] || { echo E_MISSION_GUI_TTY_REQUIRED; exit 2; }
[[ -f /opt/ros/jazzy/setup.bash && -x "$HOME/.venvs/smartdish-c-v1-py312-cpu/bin/python" ]] || { echo E_EXISTING_JAZZY_AND_C_VENV_REQUIRED; exit 2; }
for c in curl git glxinfo colcon cmake; do command -v "$c" >/dev/null || { echo "E_DEPENDENCY_MISSING=$c"; exit 2; }; done
RUNNER="$OUT/owner_once.sh"
curl -fsSL --retry 2 --connect-timeout 15 --max-time 120 "https://raw.githubusercontent.com/silverbjin/samsung_AXI/$PIN/scripts/smartdish_e_product_owner_once.sh" -o "$RUNNER"
[[ "$(git hash-object --no-filters "$RUNNER")" == "$RUNNER_BLOB" ]] || { echo E_OWNER_RUNNER_BLOB_MISMATCH; exit 2; }
# Independent witness outside the owner's exact-token process tree, no sensor/control publishers.
( unset AMENT_PREFIX_PATH COLCON_PREFIX_PATH CMAKE_PREFIX_PATH PYTHONPATH LD_LIBRARY_PATH; set +u; source /opt/ros/jazzy/setup.bash; set -u; exec /usr/bin/python3 "$OUT/probe.py" sample "$OUT" mission 0 "$PIN" "$RUN" "$STOP" ) &
SAMPLE_PID=$!
STAGE=MISSION
export SMARTDISH_E_SOURCE_SHA="$PIN" SMARTDISH_E_DIAGNOSTIC_RUN_ID="$RUN"
# No private model, no auto-confirmation, no new deadline. Existing runner enforces its own GUI/GPU and safety gates.
set +e
bash "$RUNNER" --integration-test 2>&1 | tee "$OUT/mission_console.log"
status=("${PIPESTATUS[@]}"); MISSION_RC="${status[0]}"
set -e
STAGE=MISSION_FINISHED
touch "$STOP"
set +e; wait "$SAMPLE_PID"; sampler_rc=$?; set -e
printf '%s\n' "$sampler_rc" > "$OUT/mission_sampler_exit.txt"
SAMPLE_PID=
[[ "${status[1]}" == 0 ]] || exit 2
snapshot after
exit "$MISSION_RC"
