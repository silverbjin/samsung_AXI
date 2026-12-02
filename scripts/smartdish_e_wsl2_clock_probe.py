#!/usr/bin/env python3
"""Read-only WSL2 cross-clock diagnosis; never adjusts clocks or runs a robot."""
import argparse, hashlib, json, os, platform, re, select, shutil, signal
import statistics, subprocess, sys, tarfile, threading, time
from pathlib import Path

PRODUCT_PIN = "fde75feff41b8ca6c8a985073e8c9b977d7999af"
REFERENCE_RUN = "20261130T025014Z-3895"
C_SOURCE = r'''
#include <stdio.h>
#include <string.h>
#include <sys/timex.h>
int main(void) {
    struct timex tx;
    memset(&tx, 0, sizeof(tx));
    /* modes=0: query only. Never pass ADJ_* flags. */
    int rc = adjtimex(&tx);
    if (rc < 0) { perror("adjtimex"); return 1; }
    printf("{\"state\":%d,\"tick_us\":%ld,\"freq_scaled_ppm\":%ld,"
           "\"offset\":%ld,\"status\":%d,\"maxerror_us\":%ld,"
           "\"esterror_us\":%ld,\"tai\":%d}\n",
           rc, tx.tick, tx.freq, tx.offset, tx.status,
           tx.maxerror, tx.esterror, tx.tai);
    return 0;
}
'''
PS = r'''
[Console]::OutputEncoding = New-Object System.Text.UTF8Encoding($false)
while ($null -ne ($s = [Console]::ReadLine())) {
  if ($s -eq "quit") { break }
  if ($s -notmatch '^\d+$') { continue }
  $q = [Diagnostics.Stopwatch]::GetTimestamp()
  $f = [Diagnostics.Stopwatch]::Frequency
  $u = [DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds()
  [Console]::WriteLine(("{0}|{1}|{2}|{3}" -f $s,$q,$f,$u))
  [Console]::Out.Flush()
}
'''

def sha(p):
    with p.open("rb") as f: return hashlib.file_digest(f, "sha256").hexdigest()

def emit(f, row):
    f.write(json.dumps(row, allow_nan=False, separators=(",", ":")) + "\n")
    f.flush()

def clocks():
    return dict(mono_ns=time.monotonic_ns(),
                raw_ns=time.clock_gettime_ns(time.CLOCK_MONOTONIC_RAW),
                boot_ns=time.clock_gettime_ns(time.CLOCK_BOOTTIME),
                real_ns=time.time_ns())

def capture(root, name, cmd, timeout=15):
    p = root / (name + ".txt")
    try:
        r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                           timeout=timeout)
        # Windows executables sometimes emit UTF-16LE; preserve bytes rather than guess.
        p.write_bytes(r.stdout)
        return r.returncode
    except (OSError, subprocess.TimeoutExpired) as e:
        p.write_text(type(e).__name__ + ": " + str(e)[:400] + "\n")
        return None

def local_snapshot(root, label):
    cmds = {
        "uname": ["uname", "-a"],
        "time": ["timedatectl", "status"],
        "timesync": ["timedatectl", "timesync-status"],
        "ntp_service": ["systemctl", "show", "systemd-timesyncd.service",
                        "-p", "ActiveState", "-p", "SubState", "-p", "MainPID"],
        "chrony_service": ["systemctl", "show", "chrony.service",
                           "-p", "ActiveState", "-p", "SubState"],
        "ntp_log": ["journalctl", "--no-pager", "-u", "systemd-timesyncd.service",
                    "--since=-15min", "-n", "150"],
        "clocksource": ["cat", "/sys/devices/system/clocksource/clocksource0/current_clocksource",
                       "/sys/devices/system/clocksource/clocksource0/available_clocksource"],
        "hyperv_implicit": ["cat", "/sys/module/hv_utils/parameters/timesync_implicit"],
        "windows_time": ["w32tm.exe", "/query", "/status"],
        "wsl_version": ["wsl.exe", "--version"],
        "wsl_distros": ["wsl.exe", "--list", "--verbose"],
    }
    statuses = {k: capture(root, label + "_" + k, v) for k, v in cmds.items()}
    (root / (label + "_snapshot_status.json")).write_text(json.dumps(statuses, indent=2)+"\n")

def build_helper(root):
    (root/"query_timex.c").write_text(C_SOURCE)
    rc = capture(root, "timex_build", ["cc", "-Wall", "-Wextra", "-O2",
                 str(root/"query_timex.c"), "-o", str(root/"query_timex")])
    return root/"query_timex" if rc == 0 else None

def timex_sample(helper):
    if helper is None: return {"error": "READ_ONLY_HELPER_UNAVAILABLE"}
    try:
        p = subprocess.run([str(helper)], capture_output=True, timeout=2)
        if p.returncode != 0: return {"error": "QUERY_FAILED", "exit": p.returncode}
        row = json.loads(p.stdout)
        row["freq_ppm"] = row["freq_scaled_ppm"]/65536.0
        return row
    except (OSError, ValueError, subprocess.TimeoutExpired) as e:
        return {"error": type(e).__name__}

def read_line(proc, pending, timeout=5):
    # Bound with raw clock, not the clock under diagnosis.
    end = time.clock_gettime(time.CLOCK_MONOTONIC_RAW)+timeout
    while b"\n" not in pending:
        remaining = end-time.clock_gettime(time.CLOCK_MONOTONIC_RAW)
        if remaining <= 0: raise TimeoutError("WINDOWS_QPC_REPLY_TIMEOUT")
        ready, _, _ = select.select([proc.stdout], [], [], remaining)
        if not ready: raise TimeoutError("WINDOWS_QPC_REPLY_TIMEOUT")
        chunk = os.read(proc.stdout.fileno(), 4096)
        if not chunk: raise EOFError("WINDOWS_QPC_EOF")
        pending += chunk
        if len(pending)>65536: raise ValueError("WINDOWS_QPC_REPLY_LIMIT")
    line, pending = pending.split(b"\n", 1)
    return line.decode("utf-8-sig").strip(), pending

def parse_reply(line, expected):
    fields = line.split("|")
    if len(fields)!=4: raise ValueError("QPC_FORMAT")
    token,qpc,freq,utc = map(int, fields)
    if token!=expected or freq<=0 or qpc<0 or utc<=0: raise ValueError("QPC_IDENTITY")
    return dict(token=token,qpc=qpc,qpc_frequency=freq,windows_utc_ms=utc)

def windows_worker(root, stop, helper):
    with (root/"windows_qpc.jsonl").open("x") as out, \
         (root/"timex.jsonl").open("x") as tx, \
         (root/"windows_qpc_stderr.txt").open("wb") as err:
        proc=None
        pending=b""
        seq=0
        try:
            try:
                proc=subprocess.Popen(["powershell.exe","-NoProfile","-NonInteractive",
                                       "-Command",PS],stdin=subprocess.PIPE,
                                      stdout=subprocess.PIPE,stderr=err,bufsize=0)
            except OSError as e:
                emit(out,{"error":type(e).__name__,"stage":"START"})
            while not stop.is_set():
                t0=clocks()
                emit(tx,dict(clocks=t0,**timex_sample(helper)))
                if proc is not None:
                    try:
                        before=clocks()
                        proc.stdin.write((str(seq)+"\n").encode("ascii"));proc.stdin.flush()
                        reply,pending=read_line(proc,pending)
                        after=clocks()
                        emit(out,dict(before=before,after=after,**parse_reply(reply,seq)))
                    except (OSError,ValueError,EOFError,TimeoutError) as e:
                        emit(out,{"error":type(e).__name__,"message":str(e),"token":seq})
                        close_process(proc);proc=None
                seq+=1
                stop.wait(1.0)
        finally:
            if proc is not None: close_process(proc)

def close_process(proc):
    try:
        proc.stdin.write(b"quit\n");proc.stdin.flush()
    except (OSError,ValueError): pass
    try: proc.stdin.close()
    except OSError: pass
    try: proc.wait(timeout=3)
    except subprocess.TimeoutExpired:
        proc.terminate()
        try: proc.wait(timeout=2)
        except subprocess.TimeoutExpired: proc.kill();proc.wait(timeout=2)
    proc.stdout.close()

def summarize(rows, windows, tx):
    if len(rows)<2: return {"scope":"DIAGNOSTICS_ONLY","error":"INSUFFICIENT_LINUX_SAMPLES"}
    a,b=rows[0],rows[-1]
    spans={k:(b[k]-a[k])/1e9 for k in ("mono_ns","raw_ns","boot_ns","real_ns")}
    if spans["mono_ns"]<=0 or spans["raw_ns"]<=0:
        return {"scope":"DIAGNOSTICS_ONLY","error":"NONPOSITIVE_CLOCK_SPAN"}
    jumps=[]
    for x,y in zip(rows,rows[1:]):
        dm=y["mono_ns"]-x["mono_ns"]
        dr=y["real_ns"]-x["real_ns"]
        if abs(dr-dm)>50_000_000:
            jumps.append({"mono_elapsed_s":(y["mono_ns"]-a["mono_ns"])/1e9,
                          "real_ns":y["real_ns"],"real_minus_mono_step_ms":(dr-dm)/1e6})
    valid=[r for r in windows if "qpc" in r and
           0<=r["after"]["raw_ns"]-r["before"]["raw_ns"]<=100_000_000]
    result={"scope":"DIAGNOSTICS_ONLY_NOT_RELEASE_PASS",
            "linux_samples":len(rows),"elapsed_s":spans,
            "raw_relative_to_mono_percent":100*(spans["raw_ns"]/spans["mono_ns"]-1),
            "real_minus_mono_jumps":jumps,
            "jump_spacing_mono_s":[y["mono_elapsed_s"]-x["mono_elapsed_s"] for x,y in zip(jumps,jumps[1:])],
            "windows_total_samples":len(windows),"windows_bracket_le_100ms":len(valid),
            "timex_samples":len(tx),"timex_success":sum("tick_us" in r for r in tx),
            "tick_us_values":sorted(set(r["tick_us"] for r in tx if "tick_us" in r)),
            "freq_ppm_values":sorted(set(r["freq_ppm"] for r in tx if "freq_ppm" in r))}
    if len(valid)>=2:
        x,y=valid[0],valid[-1]
        if x["qpc_frequency"]==y["qpc_frequency"] and y["qpc"]>x["qpc"]:
            q=(y["qpc"]-x["qpc"])/x["qpc_frequency"]
            slopes={}
            for k in ("mono_ns","raw_ns","boot_ns","real_ns"):
                low=(y["before"][k]-x["after"][k])/1e9
                high=(y["after"][k]-x["before"][k])/1e9
                if low<=high:
                    slopes[k]={"midpoint_percent":100*((low+high)/2/q-1),
                               "lower_percent":100*(low/q-1),"upper_percent":100*(high/q-1)}
            result["qpc_reference"]={"elapsed_s":q,"relative_linux_rates":slopes,
                 "windows_utc_minus_qpc_elapsed_s":(y["windows_utc_ms"]-x["windows_utc_ms"])/1000-q,
                 "note":"Rate bounds use cross-process brackets; QPC is a host elapsed-time reference, not external UTC truth."}
    return result

def self_test():
    assert parse_reply("7|1000|100|1700000000000",7)["qpc"]==1000
    try: parse_reply("8|1000|100|1700000000000",7)
    except ValueError: pass
    else: raise AssertionError("wrong token accepted")
    def row(m,r,w):return dict(mono_ns=m,raw_ns=r,boot_ns=m,real_ns=w)
    a=row(0,0,0); b=row(1_000_000_000,1_020_000_000,1_600_000_000)
    v=summarize([a,b],[],[{"tick_us":9800,"freq_ppm":0}])
    assert abs(v["raw_relative_to_mono_percent"]-2)<1e-8
    assert v["real_minus_mono_jumps"][0]["real_minus_mono_step_ms"]==600
    from tempfile import TemporaryDirectory
    with TemporaryDirectory() as tmp:
        helper=build_helper(Path(tmp))
        assert helper is not None
        result=timex_sample(helper)
        assert "tick_us" in result and result["tick_us"]>0, result
        print("E_CLOCK_PROBE_LINUX_READ_ONLY_SELFTEST_PASS",json.dumps(result))
    print("E_CLOCK_PROBE_FIXTURE_SELFTEST_PASS")

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--seconds",type=int,default=180)
    p.add_argument("--self-test",action="store_true")
    a=p.parse_args()
    if a.self_test: self_test();return 0
    if not 90<=a.seconds<=300: p.error("seconds must be 90..300")
    if "microsoft" not in platform.release().lower() or os.environ.get("WSL_DISTRO_NAME")!="Ubuntu-24.04":
        p.error("Run in WSL2 Ubuntu-24.04")
    os.umask(0o077)
    run=time.strftime("%Y%m%dT%H%M%SZ",time.gmtime())+"-"+str(os.getpid())
    root=Path.home()/".local/state/smartdish-e-clock-probe"/run
    root.mkdir(parents=True,exist_ok=False)
    stop=threading.Event()
    status="COLLECTION_INCOMPLETE"
    exit_code=1
    def interrupt(_sig,_frame): stop.set()
    signal.signal(signal.SIGINT,interrupt);signal.signal(signal.SIGTERM,interrupt)
    (root/"script.sha256").write_text(sha(Path(__file__))+"  "+Path(__file__).name+"\n")
    thread=None
    try:
        local_snapshot(root,"before")
        helper=build_helper(root)
        thread=threading.Thread(target=windows_worker,args=(root,stop,helper),daemon=True)
        thread.start()
        start=time.clock_gettime(time.CLOCK_MONOTONIC_RAW)
        with (root/"linux_clock.jsonl").open("x") as out:
            while not stop.is_set() and time.clock_gettime(time.CLOCK_MONOTONIC_RAW)-start<a.seconds:
                emit(out,clocks())
                stop.wait(.2)
        status="INTERRUPTED" if stop.is_set() else "COLLECTED_REVIEW_REQUIRED"
        stop.set();thread.join(15)
        if thread.is_alive(): raise RuntimeError("WORKER_JOIN_UNPROVEN")
        local_snapshot(root,"after")
        def load(name):
            f=root/name
            return [json.loads(l) for l in f.read_text().splitlines()] if f.exists() else []
        summary=summarize(load("linux_clock.jsonl"),load("windows_qpc.jsonl"),load("timex.jsonl"))
        (root/"summary.json").write_text(json.dumps(summary,indent=2)+"\n")
        print(json.dumps(summary,indent=2))
        exit_code=0 if status=="COLLECTED_REVIEW_REQUIRED" else 130
    except Exception as e:
        (root/"first_error.txt").write_text(repr(e)+"\n")
        status="COLLECTION_INCOMPLETE"
    finally:
        stop.set()
        if thread is not None: thread.join(15)
        if thread is not None and thread.is_alive():
            print("E_CLOCK_PROBE_LIVE_WORKER_ARCHIVE_BLOCKED",file=sys.stderr);return 2
        # Executable is generated locally, not needed for evidence; source and query records remain.
        (root/"query_timex").unlink(missing_ok=True)
        (root/"receipt.json").write_text(json.dumps(dict(run_id=run,host=platform.node(),
            scope="READ_ONLY_CLOCK_DIAGNOSTICS",reference_run=REFERENCE_RUN,product_pin=PRODUCT_PIN,
            status=status,exit_code=exit_code,requested_duration_s=a.seconds),indent=2)+"\n")
        files=sorted(f for f in root.iterdir() if f.is_file() and f.name!="SHA256SUMS")
        (root/"SHA256SUMS").write_text("".join(sha(f)+"  "+f.name+"\n" for f in files))
        archive=Path(str(root)+".tar.gz")
        tmp=Path(str(archive)+".tmp")
        with tarfile.open(tmp,"w:gz") as t:t.add(root,arcname=root.name)
        os.replace(tmp,archive)
        side=Path(str(archive)+".sha256")
        side.write_text(sha(archive)+"  "+archive.name+"\n")
        print("E_CLOCK_PROBE_ARCHIVE="+str(archive))
        print("E_CLOCK_PROBE_SHA256="+str(side))
        print("E_CLOCK_PROBE_REVIEW_REQUIRED")
    return exit_code

if __name__=="__main__": sys.exit(main())
