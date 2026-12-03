#!/usr/bin/env bash
# Owner-side, read-only replay of one existing P3 archive. No motion, no model call.
set -eo pipefail
umask 077
runtime=52f751b10a0435e3540c2b63858a1cda2cc7f68c
reviewer=0a0687e26811aac5f2ba9d8b8961776f66c14beb
run=20261203T011500Z-300004
archive_hash=13dc685cf3559f1c06220c72daef8102fc93fd4a6d1c3e13f221579d5b14c25f
repo="$HOME/samsung_AXI_e_product_recovery/$runtime"
root="$HOME/.local/state/smartdish-e-product/$runtime/runs/$run"
archive="$root/a04-live.tar.gz"
out="$root/p3-b1-full-review-$reviewer"
lock="$HOME/.local/state/smartdish-rtf-stage-evidence/delegated-d.lock"
test "$(id -u)" -ne 0
test -d "$root"
test -f "$archive" && test -f "$archive.sha256" && test -f "$lock"
# Open the existing lock without truncating it. No concurrent Owner execution.
exec 9<"$lock"
flock -n 9 || { echo OWNER_LOCK_BUSY >&2; exit 1; }
test "$(sha256sum "$archive" | cut -d' ' -f1)" = "$archive_hash"
test "$(awk 'NR==1 {print $1}' "$archive.sha256")" = "$archive_hash"
# Validate a single arm, never invoke the four-arm BAAB verdict on artificial arms.
validate() {
 python3 - "$1" "$runtime" "$reviewer" "$run" "$archive_hash" <<'PY'
import hashlib,json,math,pathlib,re,sys
p=pathlib.Path(sys.argv[1])
runtime,reviewer,run,archive_hash=sys.argv[2:]
def need(x,msg):
    if not x:raise ValueError(msg)
def finite(x):
    return type(x) in (int,float) and math.isfinite(x)
def equal(a,b):
    return finite(a) and math.isclose(a,b,rel_tol=1e-10,abs_tol=1e-10)
data=p.read_bytes()
r=json.loads(data,parse_constant=lambda x: (_ for _ in ()).throw(ValueError(x)))
need(r["source_sha"]==runtime and r["run_id"]==run and r["arm"]=="B1_LOADED" and r["mode"]=="LOADED","IDENTITY")
need(r["archive_sha256"]==r["tar_sha256"]==archive_hash,"ARCHIVE")
need(r["scope"]=="P3_INDEPENDENT_ROUTE_DIAGNOSTIC" and r["product_acceptance"] is False and r["goal_pass"] is False and r["ai_enabled"] is False,"SCOPE")
need(r["leg"]=="TO_RETURN" and r["start_station"]=="T03" and r["destination_id"]=="DISH_RETURN","ROUTE")
need(re.fullmatch("[0-9a-f]{32}",r["goal_uuid"]) and r["goal_uuid"]!="0"*32,"UUID")
ids=r["loaded_entity_ids"]
need(len(ids)==3 and len(set(ids))==3 and all(type(x) is int and x>0 for x in ids),"IDS")
fp=r["fingerprint"]
keys={"host","renderer","packages","robot","world","bridge","params","map","localization","observer","rviz_fps","perf_profile","route_contract"}
need(set(fp)==keys and fp["rviz_fps"]==10 and fp["perf_profile"]=="ACCEPT" and fp["route_contract"]=="P3_ROUTE_ADMISSION_V2","FINGERPRINT")
need(all(isinstance(fp[k],str) and fp[k] for k in keys-{"rviz_fps"}),"FINGERPRINT_VALUE")
need("D3D12" in fp["renderer"] and "NVIDIA" in fp["renderer"],"RENDERER")
route=r["route"];points=route["resampled"]
need(len(points)==101 and all(len(v)==2 and all(finite(x) for x in v) for v in points),"ROUTE_POINTS")
need(all(len(route[k])==2 and all(finite(x) for x in route[k]) for k in ("start","end")),"ROUTE_ENDPOINTS")
need(points[0]==route["start"] and all(equal(a,b) for a,b in zip(points[-1],route["end"])),"ROUTE_ENDPOINT_MATCH")
need(equal(route["length_m"],6.972466183280753),"PRIOR_ROUTE")
m=r["rtf"]
need(m==r["all_metrics"]["TO_RETURN"] and set(r["all_metrics"])=={"TO_TABLE","TO_RETURN","TO_HOME","ALL_ACTIVE"},"WINDOWS")
need(m["samples"]==1964 and equal(m["native_rtf"],0.3281040329398197),"PRIOR_RTF")
for v in r["all_metrics"].values():
    need(v["samples"]>=80 and all(type(v[k]) is int and v[k]>0 for k in ("sim_ns","real_ns","wall_ns")),"METRIC_COUNT")
    need(equal(v["native_rtf"],v["sim_ns"]/v["real_ns"]) and equal(v["native_real_to_steady"],v["real_ns"]/v["wall_ns"]) and .95<=v["native_real_to_steady"]<=1.05,"METRIC_CLOCK")
need(r["stop_review"]=="RAW_STOP_DWELL_REPLAY_PASS" and r["physical_review"]=="P3_ECM_ROUTE_PASS" and r["safety_review"]=="P3_SAFETY_CHAIN_PASS" and r["direct_velocity_commands"]==0,"SAFETY")
need(r["physical"]["pass"] is True and r["physical"]["completed_leg_count"]==3,"PHYSICAL")
tr=r["transfer_review"]
need([x["operation"] for x in tr]==["LOAD","UNLOAD"] and all(x["ids"]==ids and re.fullmatch("[0-9a-f]{64}",x["receipt_sha256"]) and x["samples"]>0 and x["service"] for x in tr),"TRANSFER")
e=r["ecm_tail"]
need(e["complete_rows"]==219331 and e["raw_sha256"]=="f4dcb7126493828a191332f92b5d1261dc88ae50d12ddc1bb0da5c0cdc6e4dad" and e["derivative_sha256"]=="dce34c6111d0f2b6fb75af7987d5ced2c4c186e2cead52a178a0de13ac2a0dff","ECM")
need(e["excluded_post_route_tail"]==[{"line":219333,"fields":14,"sim_ns":219332000000,"sha256":"a63ddc36d798d0fbdbd29af9f79c252f76d9896a83d7e74e5baa66cf458d46da"}],"ECM_TAIL")
need(r["internal_files"]==140 and r["expanded_bytes"]==903161386 and r["raw_spool_bytes"]==545800509,"PRIOR_INTAKE")
need(r["terminal_scope"]=="POST_MISSION_SHUTDOWN_RED_DIAGNOSTIC_ONLY","SHUTDOWN")
print("B1_SINGLE_ARM_RECEIPT_CONTRACT_PASS")
print("FULL_REVIEW_RECEIPT_SHA256="+hashlib.sha256(data).hexdigest())
PY
}
if test -e "$out"; then
  test -d "$out"
  (cd "$out"; sha256sum -c SHA256SUMS)
  validate "$out/full_review.json"
  printf 'FULL_REVIEW_RECEIPT_PATH=%s/full_review.json\n' "$out"
  echo EXISTING_RECEIPT_REUSED_NO_REPLAY
  exit 0
fi
test -d "$repo/.git" || git -C "$repo" rev-parse --git-dir >/dev/null
# Only fetch the known reviewer commit if it is not present. No checkout or credential change.
if ! git -C "$repo" cat-file -e "$reviewer^{commit}" 2>/dev/null; then
  test "$(git -C "$repo" remote get-url origin)" = "https://github.com/silverbjin/samsung_AXI.git"
  git -C "$repo" fetch origin "$reviewer"
fi
test "$(git -C "$repo" rev-parse "$reviewer^{commit}")" = "$reviewer"
git -C "$repo" merge-base --is-ancestor "$runtime" "$reviewer"
scratch="$(mktemp -d)"
stage="$(mktemp -d "$root/.p3-b1-receipt-stage.XXXXXXXX")"
trap 'rm -rf -- "$scratch"; if test -n "$stage"; then rm -rf -- "$stage"; fi' EXIT
git -C "$repo" archive "$reviewer" scripts src/smartdish_robot | tar -x -C "$scratch"
source /opt/ros/jazzy/setup.bash
export PYTHONPATH="$scratch/scripts:$scratch/src/smartdish_robot:${PYTHONPATH:-}"
python3 "$scratch/scripts/smartdish_qw_to_return_p3_review.py" --pin "$runtime" --run "$run" --arm B1_LOADED > "$stage/full_review.json"
validate "$stage/full_review.json"
test "$(sha256sum "$archive" | cut -d' ' -f1)" = "$archive_hash"
python3 - "$stage" "$runtime" "$reviewer" "$run" "$archive_hash" <<'PY'
import hashlib,json,pathlib,sys
p=pathlib.Path(sys.argv[1])
runtime,reviewer,run,archive_hash=sys.argv[2:]
r=p/"full_review.json"
manifest={"runtime_sha":runtime,"reviewer_sha":reviewer,"run_id":run,"arm":"B1_LOADED","claim_id":"P3_B1_52f751b_300004","archive_sha256":archive_hash,"full_review_receipt_sha256":hashlib.sha256(r.read_bytes()).hexdigest(),"scope":"OWNER_READ_ONLY_EXISTING_ARCHIVE_REPLAY","reviewer_exit":0,"product_acceptance":False,"goal_pass":False}
(p/"capture_manifest.json").write_text(json.dumps(manifest,sort_keys=True,indent=2)+"\n")
PY
(cd "$stage"; sha256sum full_review.json capture_manifest.json > SHA256SUMS; sha256sum -c SHA256SUMS)
test ! -e "$out"
mv -T "$stage" "$out"
stage=""
printf 'FULL_REVIEW_RECEIPT_PATH=%s/full_review.json\n' "$out"
printf 'FULL_REVIEW_RECEIPT_SHA256=%s\n' "$(sha256sum "$out/full_review.json" | cut -d' ' -f1)"
echo B1_RECEIPT_CAPTURE_COMPLETE_NO_MOTION
