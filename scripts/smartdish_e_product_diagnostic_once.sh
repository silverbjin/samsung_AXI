#!/usr/bin/env bash
# Single diagnostic package for explicitly selected WSL2 synthetic integration only.
set -Eeuo pipefail
umask 077
PIN="${SMARTDISH_E_DIAGNOSTIC_SHA:-}"
[[ "$PIN" =~ ^[0-9a-f]{40}$ && $# == 0 && -t 0 ]] || { echo E_DIAGNOSTIC_PIN_AND_TTY_REQUIRED;exit 2; }
[[ -n "${WSL_DISTRO_NAME:-}" && -z "${GITHUB_ACTIONS:-}" && "${CI:-}" != true ]] || { echo E_DIAGNOSTIC_WSL2_REQUIRED;exit 2; }
RAW="https://raw.githubusercontent.com/silverbjin/samsung_AXI/$PIN/scripts"
OUT="$HOME/.local/state/smartdish-e-diagnostics/$(date -u +%Y%m%dT%H%M%SZ)-$$"
mkdir -p "$OUT"
TMP="$(mktemp -d)"
trap 'rm -rf -- "$TMP"' EXIT
for name in smartdish_e_product_diagnostic_once.sh smartdish_e_product_diagnostic_bundle.py smartdish_e_product_owner_bootstrap.sh; do
  curl -fsSL --retry 2 --connect-timeout 15 --max-time 120 "$RAW/$name" -o "$TMP/$name"
done
cmp -s "${BASH_SOURCE[0]}" "$TMP/smartdish_e_product_diagnostic_once.sh" || { echo E_DIAGNOSTIC_SELF_PIN_MISMATCH;exit 2; }
# Keep real stdin TTY for existing Owner consent. Do not use script/PTY to spoof it.
{
  printf 'host=%s\nsource_pin=%s\n' "$(hostname)" "$PIN"
  uname -a
  free -h
  lscpu
  printf 'expected_gpu=%s\n' "${SMARTDISH_E_EXPECT_GPU:-AUTO}"
  glxinfo -B || true
  if command -v nvidia-smi >/dev/null; then nvidia-smi || true; fi
} > "$OUT/host_preflight.log" 2>&1
set +e
SMARTDISH_E_BOOTSTRAP_SHA="$PIN" bash "$TMP/smartdish_e_product_owner_bootstrap.sh" --integration-test 2>&1 | tee "$OUT/terminal.log"
status=("${PIPESTATUS[@]}")
rc="${status[0]}"
/usr/bin/python3 "$TMP/smartdish_e_product_diagnostic_bundle.py" --work "$OUT" --pin "$PIN" --exit-code "$rc" --home "$HOME"
bundle_rc=$?
set -e
[[ "$bundle_rc" == 0 && "${status[1]}" == 0 ]] || exit 2
exit "$rc"
