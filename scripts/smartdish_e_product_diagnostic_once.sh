#!/usr/bin/env bash
# Exact invocation evidence wrapper. Default synthetic; private run requires explicit release PIN and existing Owner consent.
set -Eeuo pipefail
umask 077
PIN="${SMARTDISH_E_DIAGNOSTIC_SHA:-}"
MODE="${1:---integration-test}"
RUN="$(date -u +%Y%m%dT%H%M%SZ)-$$"
HOST="$(hostname)"
OUT="$HOME/.local/state/smartdish-e-diagnostics/$RUN"
mkdir -p "$(dirname "$OUT")";mkdir "$OUT"
TMP=""
stage=INIT
interrupted=0
: > "$OUT/terminal.log"
# Fallback does not require a network download. Only this invocation's local logs.
finish() {
  rc=$?
  trap - EXIT
  # Preserve the bounded finalization of an already terminated child.
  trap '' INT TERM
  set +e
  printf 'run_id=%s\nhost=%s\nsource_pin=%s\nmode=%s\nstage=%s\nchild_exit=%s\n' "$RUN" "$HOST" "$PIN" "$MODE" "$stage" "$rc" > "$OUT/wrapper_status.txt"
  bundle_rc=2
  if [[ -n "$TMP" && -f "$TMP/smartdish_e_product_diagnostic_bundle.py" && "$stage" == CHILD_FINISHED ]]; then
    /usr/bin/python3 "$TMP/smartdish_e_product_diagnostic_bundle.py" --work "$OUT" --pin "$PIN" --exit-code "$rc" --home "$HOME" --run-id "$RUN" --host "$HOST" --mode="$MODE"
    bundle_rc=$?
  fi
  if [[ ! -f "$OUT.tar.gz" || ! -f "$OUT.tar.gz.sha256" ]]; then
    printf '{"archive_status":"INCOMPLETE","reason":"EARLY_FAILURE_OR_COLLECTOR_UNAVAILABLE","run_id":"%s","child_exit":%s}\n' "$RUN" "$rc" > "$OUT/fallback_manifest.json"
    (cd "$OUT" && find . -type f ! -name SHA256SUMS -print0 | sort -z | xargs -0 -r sha256sum > SHA256SUMS)
    if tar -C "$OUT" -czf "$OUT.tar.gz.tmp" . && mv "$OUT.tar.gz.tmp" "$OUT.tar.gz" && sha256sum "$OUT.tar.gz" > "$OUT.tar.gz.sha256"; then
      echo "E_UNIFIED_DIAGNOSTICS=$OUT.tar.gz"
      echo "E_UNIFIED_DIAGNOSTICS_SHA256=$OUT.tar.gz.sha256"
      echo E_UNIFIED_DIAGNOSTICS_INCOMPLETE
    else echo E_UNIFIED_DIAGNOSTICS_ARCHIVE_FAILED;fi
  fi
  [[ -z "$TMP" ]] || rm -rf -- "$TMP"
  if [[ "$rc" != 0 ]]; then exit "$rc";fi
  exit "$bundle_rc"
}
trap finish EXIT
# Terminal INT/TERM may interrupt a child before its receipt is emitted;
# package only stable local wrapper logs in that case, never live owner files.
interruption() {
  interrupted="$1"
  if [[ "$stage" != CHILD ]]; then stage=INTERRUPTED;exit "$interrupted";fi
  # Foreground terminal signals also reach the child. Do not exit before the
  # foreground pipeline returns and final receipts have been emitted.
}
trap 'interruption 130' INT
trap 'interruption 143' TERM
[[ $# -le 1 && "$MODE" =~ ^--(integration-test|run)$ ]] || { echo E_DIAGNOSTIC_MODE_INVALID | tee -a "$OUT/terminal.log";exit 2; }
if [[ "$MODE" == --run ]]; then
  [[ "${SMARTDISH_E_OWNER_RELEASE_SHA:-}" == "$PIN" && "$PIN" =~ ^[0-9a-f]{40}$ ]] || { echo E_DIAGNOSTIC_PRIVATE_RELEASE_PIN_REQUIRED | tee -a "$OUT/terminal.log";exit 2; }
fi
[[ "$PIN" =~ ^[0-9a-f]{40}$ && -t 0 ]] || { echo E_DIAGNOSTIC_PIN_AND_TTY_REQUIRED | tee -a "$OUT/terminal.log";exit 2; }
[[ -n "${WSL_DISTRO_NAME:-}" && -z "${GITHUB_ACTIONS:-}" && "${CI:-}" != true ]] || { echo E_DIAGNOSTIC_WSL2_REQUIRED | tee -a "$OUT/terminal.log";exit 2; }
RAW="https://raw.githubusercontent.com/silverbjin/samsung_AXI/$PIN/scripts"
TMP="$(mktemp -d)"
stage=DOWNLOAD
for name in smartdish_e_product_diagnostic_once.sh smartdish_e_product_diagnostic_bundle.py smartdish_e_product_owner_bootstrap.sh; do
  curl -fsSL --retry 2 --connect-timeout 15 --max-time 120 "$RAW/$name" -o "$TMP/$name" 2>&1 | tee -a "$OUT/terminal.log"
done
cmp -s "${BASH_SOURCE[0]}" "$TMP/smartdish_e_product_diagnostic_once.sh" || { echo E_DIAGNOSTIC_SELF_PIN_MISMATCH | tee -a "$OUT/terminal.log";exit 2; }
stage=HOST_PREFLIGHT
{
  printf 'host=%s\nsource_pin=%s\nrun_id=%s\n' "$HOST" "$PIN" "$RUN"
  uname -a
  free -h
  lscpu
  printf 'expected_gpu=%s\n' "${SMARTDISH_E_EXPECT_GPU:-AUTO}"
  glxinfo -B || true
  if command -v nvidia-smi >/dev/null; then nvidia-smi || true; fi
} > "$OUT/host_preflight.log" 2>&1
export SMARTDISH_E_DIAGNOSTIC_RUN_ID="$RUN"
stage=CHILD
set +e
SMARTDISH_E_BOOTSTRAP_SHA="$PIN" bash "$TMP/smartdish_e_product_owner_bootstrap.sh" "$MODE" 2>&1 | (trap '' INT TERM;exec tee -a "$OUT/terminal.log")
status=("${PIPESTATUS[@]}")
rc="${status[0]}"
stage=CHILD_FINISHED
set -e
[[ "${status[1]:-1}" == 0 ]] || exit 2
# If the terminal was interrupted but the child reports a different status,
# preserve the child status and a separate interruption receipt.
printf 'signal_exit=%s\nchild_exit=%s\n' "$interrupted" "$rc" > "$OUT/interrupt_receipt.txt"
exit "$rc"
