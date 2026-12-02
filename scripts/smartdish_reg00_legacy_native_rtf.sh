#!/usr/bin/env bash
# REG00: historical source unchanged; separate diagnostic Native stats capture.
set -Eeuo pipefail
PIN=efedaf38aca421bcdd3056584483b9a85f00ba8b
MODE="${1:---manual}"
case "$MODE" in --manual|--sentinelx-dev) ;; *) exit 2;; esac
[[ -n "${WSL_DISTRO_NAME:-}" && "$EUID" != 0 ]] || exit 2
[[ "$MODE" != --sentinelx-dev || "$(hostname | tr '[:upper:]' '[:lower:]')" == desktop-edhhfag ]] || exit 2
BASE="$HOME/.local/state/smartdish-reg00"
mkdir -p "$BASE"
exec 9>"$BASE/lock"
flock -n 9 || { echo REG00_ALREADY_RUNNING; exit 2; }
if ps -eo comm | grep -Eq '^(gz|ruby|rviz2|parameter_bridg)$'; then echo REG00_EXISTING_SIM_HOLD; exit 2; fi
ROOT="$HOME/samsung_AXI_E"
if [[ ! -d "$ROOT/.git" ]] || [[ "$(git -C "$ROOT" rev-parse HEAD)" != "$PIN" ]]; then
 ROOT="$HOME/samsung_AXI_REG00/$PIN"
 if [[ ! -d "$ROOT/.git" ]]; then
  mkdir -p "$(dirname "$ROOT")"
  git clone --no-checkout https://github.com/silverbjin/samsung_AXI.git "$ROOT"
  git -C "$ROOT" checkout --detach "$PIN"
 fi
fi
[[ "$(git -C "$ROOT" rev-parse HEAD)" == "$PIN" && "$(git -C "$ROOT" remote get-url origin)" == https://github.com/silverbjin/samsung_AXI.git && -z "$(git -C "$ROOT" status --porcelain --untracked-files=no)" ]] || { echo REG00_PIN_OR_DIRTY_HOLD; exit 2; }
unset LIBGL_ALWAYS_SOFTWARE LIBGL_ALWAYS_INDIRECT MESA_LOADER_DRIVER_OVERRIDE
export GALLIUM_DRIVER=d3d12 MESA_D3D12_DEFAULT_ADAPTER_NAME=NVIDIA
# Scoped WSLg profile: default Qt failed before motion, wayland/Ogre failed;
# XCB/GLX with no WAYLAND_DISPLAY survived a bounded no-motion probe.
export QT_QPA_PLATFORM=xcb QT_XCB_GL_INTEGRATION=xcb_glx
unset WAYLAND_DISPLAY
export SMARTDISH_E_EXPECTED_SHA="$PIN" ROS_DOMAIN_ID=196 ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST
export GZ_PARTITION="smartdish_reg00_$(date -u +%Y%m%dT%H%M%SZ)-$$"
set +u
source /opt/ros/jazzy/setup.bash
set -u
D="$BASE/$(date -u +%Y%m%dT%H%M%SZ)-$$"
mkdir "$D"
glxinfo -B > "$D/gpu.txt"
grep -Fq NVIDIA "$D/gpu.txt" || { echo REG00_GPU_HOLD; exit 2; }
printf "QT_QPA_PLATFORM=%s\nQT_XCB_GL_INTEGRATION=%s\nWAYLAND_DISPLAY=unset\nGALLIUM_DRIVER=%s\n" "$QT_QPA_PLATFORM" "$QT_XCB_GL_INTEGRATION" "$GALLIUM_DRIVER" > "$D/profile.txt"
echo "REG00_EVIDENCE=$D"
cat > "$D/operator.py" <<'PY'
import os,sys,subprocess,threading,time,json,pty,select,errno,signal,re
from pathlib import Path
root,out=map(Path,sys.argv[1:3]);mode=sys.argv[3];pin=os.environ["SMARTDISH_E_EXPECTED_SHA"]
before=set((root/"generated/smartdish_e").glob("*"))
stop=threading.Event()
monitor=[]
def stats():
    p=None
    try:
        deadline=time.monotonic()+900
        while not stop.is_set() and time.monotonic()<deadline:
            try:
                topics=subprocess.check_output(["gz","topic","-l"],text=True,timeout=5)
                if "/world/restaurant/stats" in topics.splitlines():break
            except (subprocess.SubprocessError,OSError):pass
            stop.wait(2)
        else:return
        with (out/"native_stats.stderr").open("w") as err,(out/"native_stats.jsonl").open("w") as f:
            p=subprocess.Popen(["stdbuf","-oL","gz","topic","-e","-t","/world/restaurant/stats","--json-output"],stdout=subprocess.PIPE,stderr=err,text=True)
            monitor.append(p)
            if stop.is_set():p.terminate()
            buf="";dec=json.JSONDecoder()
            for line in p.stdout:
                if stop.is_set():break
                buf+=line
                while buf.strip():
                    buf=buf.lstrip()
                    try:r,n=dec.raw_decode(buf)
                    except ValueError:break
                    buf=buf[n:]
                    f.write(json.dumps({"steady_ns":time.monotonic_ns(),"stats":r})+"\n");f.flush()
                if len(buf)>1000000:raise RuntimeError("stats JSON framing")
    except Exception as e:(out/"native_stats.error").write_text(repr(e))
    finally:
        if p is not None and p.poll() is None:
            p.terminate()
            try:p.wait(timeout=3)
            except subprocess.TimeoutExpired:p.kill();p.wait()
def review(rc):
    runs=set((root/"generated/smartdish_e").glob("*"))-before
    r={"source_sha":pin,"operator":mode,"exit_code":rc,"owner_acceptance":"HOLD","comparison_boundary":"legacy DDS goal/result witness; not exact Nav2 accepted/terminal","native_rtf":{}}
    if len(runs)!=1:r["error"]="RUN_ID_AMBIGUOUS"
    else:
        run=runs.pop();r["run_id"]=run.name;r["original_evidence"]=str(run)
        try:
            e=json.loads((run/"live_evidence.json").read_text());r["verdict"]=e["verdict"];r["summary"]=json.loads((run/"summary.json").read_text())
            def ns(x):return int(x.get("sec",0))*10**9+int(x.get("nsec",0))
            a=[]
            for line in (out/"native_stats.jsonl").read_text().splitlines():
                x=json.loads(line);s=x["stats"];a.append((x["steady_ns"],ns(s.get("simTime",s.get("sim_time",{}))),ns(s.get("realTime",s.get("real_time",{}))),s.get("paused",False)))
            spans={g["leg"]:(g["t"],v["t"]) for g,v in zip(e["goals"],e["results"]) if g["leg"]==v["leg"]}
            if len(spans)==3:spans["ALL_ACTIVE"]=(e["goals"][0]["t"],e["results"][-1]["t"])
            for k,(lo,hi) in spans.items():
                rows=[x for x in a if lo*1e9<=x[0]<=hi*1e9]
                if len(rows)<2:continue
                x,y=rows[0],rows[-1];ds=y[1]-x[1];dr=y[2]-x[2];dw=y[0]-x[0]
                if min(ds,dr,dw)<=0:continue
                r["native_rtf"][k]={"samples":len(rows),"native":ds/dr,"steady":ds/dw,"wall_s":hi-lo,"sim_s":ds/1e9,"paused":sum(bool(z[3]) for z in rows),"max_gap_s":max((v[0]-u[0])/1e9 for u,v in zip(rows,rows[1:])),"edge_s":[(x[0]-lo*1e9)/1e9,(hi*1e9-y[0])/1e9],"rewinds":sum(v[1]<u[1] or v[2]<u[2] for u,v in zip(rows,rows[1:]))}
        except Exception as e:r["error"]=repr(e)
    (out/"review.json").write_text(json.dumps(r,indent=2)+"\n");print("REG00_REVIEW",json.dumps(r),flush=True)
t=threading.Thread(target=stats,daemon=True);t.start()
env=os.environ.copy();cmd=["bash",str(root/"scripts/smartdish_e_wsl2_one_shot.sh"),"--gui"]
rc=125
try:
    if mode=="--manual":
        rc=subprocess.call(cmd,env=env)
    else:
        # Delegated UI-only operator. Does not publish ROS requests directly.
        hook=out/"gui_operator";hook.mkdir()
        (hook/"sitecustomize.py").write_text("""import os,sys
if os.path.basename(sys.argv[0]) == 'smartdish_ui' and os.environ.get('REG00_DELEGATED_UI')=='1':
 import tkinter as tk
 old=tk.Tk.mainloop
 def mainloop(self,*a,**kw):
  def walk(w):
   yield w
   for c in w.winfo_children():yield from walk(c)
  def start():
   try:
    assert self.title()=='SmartDish — 테이블 선택형 식기 회수'
    ws=list(walk(self));cs=[w for w in ws if isinstance(w,tk.Canvas)];bs=[w for w in ws if isinstance(w,tk.Button) and w.cget('text')=='선택 테이블로 회수 시작'];ais=[w for w in ws if isinstance(w,tk.Checkbutton) and 'AI 검사' in w.cget('text')]
    assert len(cs)==len(bs)==len(ais)==1 and ais[0].cget('state')=='disabled'
    c=cs[0];ids=[i for i in c.find_all() if c.type(i)=='rectangle' and c.itemcget(i,'fill')=='#ffe0ad'];assert len(ids)==1
    x1,y1,x2,y2=c.coords(ids[0]);c.event_generate('<Motion>',x=int((x1+x2)/2),y=int((y1+y2)/2));c.event_generate('<Button-1>',x=int((x1+x2)/2),y=int((y1+y2)/2));self.update_idletasks()
    assert c.itemcget(ids[0],'fill')=='#f9a64d' and bs[0].cget('state')=='normal'
    print('REG00_DELEGATED_T03_GUI_INVOKE',flush=True);bs[0].invoke()
   except Exception as e:print('REG00_GUI_DELEGATION_HOLD',repr(e),flush=True)
  self.after(6000,start)
  return old(self,*a,**kw)
 tk.Tk.mainloop=mainloop
""")
        env["PYTHONPATH"]=str(hook)+":"+env.get("PYTHONPATH","");env["REG00_DELEGATED_UI"]="1"
        pid,fd=pty.fork()
        if pid==0:os.execvpe(cmd[0],cmd,env)
        sent=False;buf=b"";deadline=time.monotonic()+2800
        with (out/"terminal.log").open("wb") as log:
            while time.monotonic()<deadline:
                if not select.select([fd],[],[],1)[0]:continue
                try:b=os.read(fd,65536)
                except OSError as e:
                    if e.errno==errno.EIO:break
                    raise
                if not b:break
                log.write(b);log.flush();buf=(buf+b)[-16384:]
                if not sent and "YES-SMARTDISH-A-GOALS 입력: ".encode() in buf:
                    os.write(fd,b"YES-SMARTDISH-A-GOALS\n");sent=True
                    (out/"consent.json").write_text(json.dumps({"scope":"DELEGATED_DEV_ONLY","source_sha":pin,"entered":True})+"\n")
            else:
                os.kill(pid,signal.SIGTERM)
            _,status=os.waitpid(pid,0);rc=os.waitstatus_to_exitcode(status);os.close(fd)
finally:
    stop.set()
    for p in monitor:
        if p.poll() is None:p.terminate()
    t.join(timeout=8);review(rc)
sys.exit(rc)
PY
/usr/bin/python3 -u "$D/operator.py" "$ROOT" "$D" "$MODE"
