# Fixed PERF07 historical Owner RED replay, no ROS launch or configuration edits.
$ErrorActionPreference='Stop'
if ($env:COMPUTERNAME -ne 'DESKTOP-EDHHFAG') { throw 'WRONG_HOST' }
$linux = @'
set -Eeuo pipefail
umask 077
pin=efd51460dd3f35185f2e0df2c5915b1bd268c60d
src="$HOME/SmartDish_Diagnostics/SmartDish_G06_20261201T004411Z-4415.zip"
orig=75f98a9f9846174711850a5dfec1f141e882aa0fbb0c5221032e4ce733ca39d2
code=6f28331525cfbdb91e14231d5a1c69bde55c1672dec13e0617261f957b125c81
test -f "$src"
printf '%s  %s\n' "$orig" "$src" | sha256sum -c -
tmp="$(mktemp -d)"; trap 'rm -rf -- "$tmp"' EXIT
curl -fsSL --retry 2 --connect-timeout 15 --max-time 120 "https://raw.githubusercontent.com/silverbjin/samsung_AXI/$pin/scripts/smartdish_g06_compact.py" -o "$tmp/compact.py"
printf '%s  %s\n' "$code" "$tmp/compact.py" | sha256sum -c -
out="$HOME/SmartDish_Diagnostics/SmartDish_G06_20261201T004411Z-4415_perf07_$(date -u +%Y%m%dT%H%M%SZ)_$$.zip"
/usr/bin/python3 "$tmp/compact.py" "$src" "$out" --expected-sha "$orig"
/usr/bin/python3 - "$src" "$out" <<'PY'
import sys,json,zipfile,hashlib,pathlib
s,p=map(pathlib.Path,sys.argv[1:])
with zipfile.ZipFile(p) as z:
    assert z.testzip() is None
    m=json.loads(z.read("COMPACT_MANIFEST.json"))
assert m["scope"]=="COMPACT_DIAGNOSTIC_NOT_ACCEPTANCE" and m["acceptance"] is False and m["run_id"]=="20261201T004411Z-4415" and m["exit_code"]==1
with s.open("rb") as f:h=hashlib.file_digest(f,"sha256").hexdigest()
assert h==m["original_zip_sha256"]
with p.open("rb") as f:compact_hash=hashlib.file_digest(f,"sha256").hexdigest()
print("PERF07_ACTUAL_OWNER_RED_REPLAY="+json.dumps(dict(result="PASS_DIAGNOSTIC_ONLY",source_sha=m["source_sha"],run_id=m["run_id"],original_sha256=h,original_bytes=s.stat().st_size,compact_sha256=compact_hash,compact_bytes=p.stat().st_size,diagnostic_status=m["diagnostic_status"],archives={k:{"internal_files":v["internal_files"],"tar_sha256":v["tar_sha256"]} for k,v in m["archives"].items()},raw_records=m["archives"]["owner"]["raw_records"],motion_authorization="NONE",owner_acceptance="HOLD")))
PY
'@
$encoded=[Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($linux.Replace("`r`n","`n")))
& "$env:SystemRoot\System32\wsl.exe" -d Ubuntu-24.04 --exec /bin/bash --noprofile --norc -c "printf '%s' $encoded | /usr/bin/base64 -d | /bin/bash --noprofile --norc"
exit $LASTEXITCODE
