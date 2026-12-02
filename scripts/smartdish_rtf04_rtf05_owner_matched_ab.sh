#!/usr/bin/env bash
# Three matched product arms, same exact RTF05 source. Explicit Owner GUI consent per arm.
set -Eeuo pipefail
umask 077
PIN=f3185b76aeff48799aa8ce24219bb2774b199073
[[ "$EUID" != 0 && -t 0 && -t 1 && -n "${DISPLAY:-}" && -n "${WSL_DISTRO_NAME:-}" && -z "${GITHUB_ACTIONS:-}" && "${CI:-}" != true ]]
[[ "$(hostname | tr '[:upper:]' '[:lower:]')" == desktop-edhhfag ]]
grep -qi microsoft /proc/sys/kernel/osrelease
. /etc/os-release
[[ "$ID" == ubuntu && "$VERSION_ID" == 24.04 ]]
W=$(mktemp -d)
trap 'rm -rf -- "$W"' EXIT
git -C "$W" init -q
git -C "$W" fetch -q --depth 1 https://github.com/silverbjin/samsung_AXI.git "$PIN"
git -C "$W" checkout -q --detach FETCH_HEAD
[[ "$(git -C "$W" rev-parse HEAD)" == "$PIN" ]]
export SMARTDISH_E_SOURCE_SHA="$PIN" SMARTDISH_E_OWNER_RELEASE_SHA="$PIN"
unset LIBGL_ALWAYS_SOFTWARE LIBGL_ALWAYS_INDIRECT MESA_LOADER_DRIVER_OVERRIDE SMARTDISH_E_ARCH_CONTACT_NATIVE SMARTDISH_E_RTF04_CI_NATIVE_RECORDER
export GALLIUM_DRIVER=d3d12 MESA_D3D12_DEFAULT_ADAPTER_NAME=NVIDIA SMARTDISH_E_EXPECT_GPU=NVIDIA
export SMARTDISH_E_RTF80_OWNER_NATIVE_CONTACT=0
SESSION="$(date -u +%Y%m%dT%H%M%SZ)-$$"
OUT="$HOME/.local/state/smartdish-rtf-stage-evidence/owner-matched-$SESSION"
mkdir -p "$OUT"
echo "RTF_STAGE_PAIR_EVIDENCE=$OUT"
for arm in A B C; do
  case "$arm" in
    A) native=0; offline=0;;
    B) native=1; offline=0;;
    C) native=1; offline=1;;
  esac
  export SMARTDISH_E_RTF80_OWNER_NATIVE_RECORDER="$native" SMARTDISH_E_RTF05_OFFLINE_TF="$offline"
  RUN="$(date -u +%Y%m%dT%H%M%SZ)-$$"
  export SMARTDISH_E_DIAGNOSTIC_RUN_ID="$RUN"
  printf '\nArm %s: native=%s offline_tf=%s. 기존 실제 GUI 승인과 T03 시작을 직접 수행하십시오.\n' "$arm" "$native" "$offline"
  rc=0
  bash "$W/scripts/smartdish_e_product_owner_once.sh" --off-test || rc=$?
  EVD="$HOME/.local/state/smartdish-e-product/$PIN/runs/$RUN"
  printf '%s\n' "$EVD" > "$OUT/$arm.path"
  printf '%s\n' "$rc" > "$OUT/$arm.exit"
  # A below-target RTF metric is valid only after all preceding strict QA passed.
  # Any missing/failed mission or evidence gate stops this experiment.
  /usr/bin/python3 - "$EVD" "$OUT" "$arm" "$PIN" "$RUN" "$native" "$offline" <<'PY'
import hashlib,json,sys
from pathlib import Path
evd,out,arm,pin,run,native,offline=sys.argv[1:];evd=Path(evd);out=Path(out)
def read(p):return json.loads(p.read_text())
def need(ok,code):
    if not ok:raise SystemExit(code)
def sha(p):
    with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
qa=read(evd/"qa/owner_review.json");r=read(evd/"qa/rtf80_review.json")
need(qa["source_sha"]==r["source_sha"]==pin and qa["run_id"]==r["run_id"]==run,"AB_ID")
need(qa["result"]=="OWNER_NOMINAL_ARCHIVE_QA_PASS_REVIEW_REQUIRED" or (qa["result"]=="HOLD" and qa["first_error"]=="ValueError:OWNER_RTF80_HOLD"),"AB_STRICT_QA_REQUIRED")
for k in ("INTAKE","MANIFEST","B","RAW","SHADOW","PERF_OWNER"):need(qa["stages"][k]=="PASS","AB_QA:"+k)
need(qa["stages"]["NATIVE_RAW"]==("PASS" if native=="1" else "NOT_REQUESTED"),"AB_NATIVE_FLAG")
need(qa["stages"]["RTF05_TF_EVIDENCE"]==("PASS" if offline=="1" else "NOT_REQUESTED"),"AB_TF_FLAG")
need(r["result"] in ("RTF80_METRIC_PASS","RTF80_TARGET_NOT_MET") and set(r["windows"])=={"ALL_ACTIVE","TO_TABLE","TO_RETURN","TO_HOME"},"AB_NATIVE_METRIC")
m=read(evd/"a04_live/owner_common_input_manifest.json")
renderer=[x.strip() for x in (evd/"a04_live/renderer.log").read_text().splitlines() if "OpenGL renderer string:" in x]
need(len(renderer)==1 and "NVIDIA" in renderer[0],"AB_GPU")
common=dict(inputs=m["inputs"],installed_common_modules=m["installed_common_modules"],packages_sha256=m["packages_sha256"],renderer=renderer,host=(evd/"a04_live/host.txt").read_text().strip(),source=pin)
a=out/"A.json"
if a.exists():need(read(a)["common"]==common,"AB_ENV_DRIFT")
result=dict(arm=arm,run=run,source=pin,native_recorder=int(native),offline_tf=int(offline),common=common,windows={k:v["native_rtf"] for k,v in r["windows"].items()},archive_sha256=sha(evd/"a04-live.tar.gz"),qa_sha256=sha(evd/"qa.tar.gz"),goal_pass=False,motion_authorization="NONE")
(out/(arm+".json")).write_text(json.dumps(result,indent=2)+"\n")
print(json.dumps(result,indent=2))
PY
  sleep 3
done
/usr/bin/python3 - "$OUT" <<'PY'
import json,sys
from pathlib import Path
p=Path(sys.argv[1]);a,b,c=[json.loads((p/(x+".json")).read_text()) for x in "ABC"]
def compare(x,y):
    return {k:dict(baseline=x["windows"][k],candidate=y["windows"][k],delta_pp=100*(y["windows"][k]-x["windows"][k]),relative_pct=100*(y["windows"][k]/x["windows"][k]-1)) for k in x["windows"]}
r=dict(scope="MATCHED_OWNER_FULL_PRODUCT_SCREENING_ONE_TRIAL_PER_ARM",RTF04=compare(a,b),RTF05=compare(b,c),goal_pass=False,owner_acceptance="REVIEW_REQUIRED",motion_authorization="NONE")
(p/"summary.json").write_text(json.dumps(r,indent=2)+"\n");print(json.dumps(r,indent=2))
PY
echo "RTF_STAGE_PAIR_EVIDENCE=$OUT"
sha256sum "$OUT/summary.json"
