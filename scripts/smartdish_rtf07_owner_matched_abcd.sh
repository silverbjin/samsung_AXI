#!/usr/bin/env bash
# One exact candidate, same passive RViz for all arms. No automatic consent.
set -Eeuo pipefail
umask 077
PIN=ee53130aa8cc469e8650a20ca51b4d6e92b05fe0
[[ "$EUID" != 0 && -t 0 && -t 1 && -n "${DISPLAY:-}" && -n "${WSL_DISTRO_NAME:-}" && -z "${GITHUB_ACTIONS:-}" && "${CI:-}" != true ]]
[[ "$(hostname | tr '[:upper:]' '[:lower:]')" == desktop-edhhfag ]]
grep -qi microsoft /proc/sys/kernel/osrelease
. /etc/os-release
[[ "$ID" == ubuntu && "$VERSION_ID" == 24.04 ]]
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
[[ -f "$HERE/smartdish_rtf07_owner_matched_review.py" ]]
W=$(mktemp -d)
trap 'rm -rf -- "$W"' EXIT
git -C "$W" init -q
git -C "$W" fetch -q --depth 1 https://github.com/silverbjin/samsung_AXI.git "$PIN"
git -C "$W" checkout -q --detach FETCH_HEAD
[[ "$(git -C "$W" rev-parse HEAD)" == "$PIN" ]]
export SMARTDISH_E_SOURCE_SHA="$PIN" SMARTDISH_E_OWNER_RELEASE_SHA="$PIN"
unset LIBGL_ALWAYS_SOFTWARE LIBGL_ALWAYS_INDIRECT MESA_LOADER_DRIVER_OVERRIDE SMARTDISH_E_ARCH_CONTACT_NATIVE SMARTDISH_E_RTF04_CI_NATIVE_RECORDER
export GALLIUM_DRIVER=d3d12 MESA_D3D12_DEFAULT_ADAPTER_NAME=NVIDIA SMARTDISH_E_EXPECT_GPU=NVIDIA
export SMARTDISH_E_RTF80_OWNER_NATIVE_CONTACT=0 SMARTDISH_E_RTF07_PASSIVE_RVIZ=1
SESSION="$(date -u +%Y%m%dT%H%M%SZ)-$$"
OUT="$HOME/.local/state/smartdish-rtf-stage-evidence/rtf07-matched-$SESSION"
mkdir -p "$OUT"
echo "RTF07_STAGE_EVIDENCE=$OUT"
for arm in A B C D; do
  case "$arm" in
    A) native=0; offline=0; ingress=0;;
    B) native=1; offline=0; ingress=0;;
    C) native=1; offline=1; ingress=0;;
    D) native=1; offline=1; ingress=1;;
  esac
  export SMARTDISH_E_RTF80_OWNER_NATIVE_RECORDER="$native" SMARTDISH_E_RTF05_OFFLINE_TF="$offline" SMARTDISH_E_RTF06_TF_INGRESS="$ingress"
  RUN="$(date -u +%Y%m%dT%H%M%SZ)-$$"
  export SMARTDISH_E_DIAGNOSTIC_RUN_ID="$RUN"
  EVD="$HOME/.local/state/smartdish-e-product/$PIN/runs/$RUN"
  printf '%s\n' "$EVD" > "$OUT/$arm.path"
  printf '\nArm %s: native=%s offline_tf=%s isolated_tf=%s. 실제 GUI 승인과 T03 시작을 직접 수행하십시오.\n' "$arm" "$native" "$offline" "$ingress"
  rc=0
  bash "$W/scripts/smartdish_e_product_owner_once.sh" --off-test || rc=$?
  printf '%s\n' "$rc" > "$OUT/$arm.exit"
  /usr/bin/python3 "$HERE/smartdish_rtf07_owner_matched_review.py" --out "$OUT" --arm "$arm" --evd "$EVD" --run "$RUN" --rc "$rc"
  sleep 3
done
/usr/bin/python3 "$HERE/smartdish_rtf07_owner_matched_review.py" --out "$OUT"
echo "RTF07_STAGE_EVIDENCE=$OUT"
sha256sum "$OUT/summary.json"
