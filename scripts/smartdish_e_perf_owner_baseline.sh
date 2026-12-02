#!/usr/bin/env bash
# Owner PERF-02 diagnostic: existing product bootstrap/consent, no new authority.
set -Eeuo pipefail
umask 077
PIN="${1:-}"
BOOT_SHA="${2:-}"
[[ $# == 2 && "$PIN" =~ ^[0-9a-f]{40}$ && "$BOOT_SHA" =~ ^[0-9a-f]{64}$ ]] || { echo PERF_OWNER_PIN_AND_BOOT_HASH_REQUIRED;exit 2; }
[[ "$EUID" != 0 && -n "${WSL_DISTRO_NAME:-}" && -t 0 && -t 1 && -n "${DISPLAY:-}" && -z "${GITHUB_ACTIONS:-}" && "${CI:-}" != true ]] || { echo PERF_OWNER_WSL2_TTY_GUI_REQUIRED;exit 2; }
HOST="$(hostname)"; [[ "${HOST,,}" == desktop-edhhfag ]] || { echo PERF_OWNER_WRONG_HOST;exit 2; }
grep -qi microsoft /proc/sys/kernel/osrelease || { echo PERF_OWNER_WSL2_REQUIRED;exit 2; }
. /etc/os-release
[[ "$ID" == ubuntu && "$VERSION_ID" == 24.04 ]] || { echo PERF_OWNER_UBUNTU2404_REQUIRED;exit 2; }
RUN="$(date -u +%Y%m%dT%H%M%SZ)-$$"
WORK="$(mktemp -d)"
EVD="$HOME/.local/state/smartdish-e-product/$PIN/runs/$RUN"
BOOT_EVD="$HOME/.local/state/smartdish-e-bootstrap/$RUN"
finish() {
  rc=$?
  trap - EXIT
  rm -rf -- "$WORK"
  printf 'PERF_OWNER_SOURCE_SHA=%s\nPERF_OWNER_RUN_ID=%s\nPERF_OWNER_EXIT=%s\n' "$PIN" "$RUN" "$rc"
  printf 'PERF_OWNER_FULL_ARCHIVE=%s\nPERF_OWNER_BOOTSTRAP_ARCHIVE=%s\n' "$EVD/a04-live.tar.gz" "$BOOT_EVD.tar.gz"
  printf 'PERF_OWNER_NATIVE_RECEIPT=%s\n' "$EVD/a04_live/session/architecture_shadow/perf_native_receipt.json"
  echo 'PERF_OWNER_DIAGNOSTIC_ONLY_NOT_ACCEPTANCE'
  exit "$rc"
}
trap finish EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
curl -fsSL --connect-timeout 15 --max-time 120 "https://raw.githubusercontent.com/silverbjin/samsung_AXI/$PIN/scripts/smartdish_e_product_owner_bootstrap.sh" -o "$WORK/bootstrap.sh"
printf '%s  %s\n' "$BOOT_SHA" "$WORK/bootstrap.sh" | sha256sum -c -
unset LIBGL_ALWAYS_SOFTWARE LIBGL_ALWAYS_INDIRECT MESA_LOADER_DRIVER_OVERRIDE
export GALLIUM_DRIVER=d3d12 MESA_D3D12_DEFAULT_ADAPTER_NAME=NVIDIA SMARTDISH_E_EXPECT_GPU=NVIDIA
export SMARTDISH_E_BOOTSTRAP_SHA="$PIN" SMARTDISH_E_OWNER_RELEASE_SHA="$PIN"
export SMARTDISH_E_DIAGNOSTIC_RUN_ID="$RUN" SMARTDISH_E_PERF_NATIVE=1
# Existing real TTY, GUI, explicit Owner consent and manual T03 start retained.
bash "$WORK/bootstrap.sh" --off-test
