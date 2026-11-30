#!/usr/bin/env bash
# Deterministic isolated policy tests: no apt, no network, no host edits.
set -Eeuo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
source "$ROOT/scripts/smartdish_e_ci_apt_policy.sh"
tmp="$(mktemp -d)";trap 'rm -rf "$tmp"' EXIT
mirrors=(first second original_https);opts=()
prepare_mirror(){ current="$1"; }
timeout(){
  shift; [[ "$1" == apt-get ]]; shift
  local phase=install
  if [[ " $* " == *" update "* ]]; then phase=update
  elif [[ " $* " == *" --download-only "* ]]; then phase=download
  elif [[ " $* " != *" --no-download "* ]]; then return 99; fi
  printf '%s:%s\n' "$current" "$phase" >> "$logdir/calls"
  case "$scenario:$current:$phase" in
    download_fail:first:download|third:first:download|third:second:download)
      echo 'E: Failed to fetch https://mirror/example.deb connection timed out'; return 100;;
    download_timeout:first:download) printf '%s\n' 'Get:962 https://mirror/example.deb' 'Ign:963 https://mirror/pil.deb'; return 124;;
    timeout_unknown:first:download) echo 'Reading package lists...'; return 124;;
    timeout_hash:first:download) printf '%s\n' 'Get:1 https://mirror/example.deb' 'Ign:2 https://mirror/pil.deb' 'Hash Sum mismatch'; return 124;;
    update_fail:first:update) echo 'E: Failed to fetch InRelease'; return 100;;
    trust:first:update) echo 'E: The repository is not signed'; return 100;;
    bad_hash:first:download) echo 'E: Failed to fetch example.deb Hash Sum mismatch'; return 100;;
    dependency:first:download) echo 'E: Unable to correct problems, held broken packages'; return 100;;
    dpkg:first:install) echo 'E: Sub-process /usr/bin/dpkg returned an error code (1)'; return 100;;
  esac
  return 0
}
run_case(){
  scenario="$1"; local expected="$2" calls="$3" rc=0
  logdir="$tmp/$scenario";mkdir -p "$logdir"
  smartdish_apt_acquire fixture-package > "$logdir/console" 2>&1 || rc=$?
  [[ "$rc" == "$expected" ]] || { cat "$logdir/console"; return 1; }
  [[ "$(paste -sd, "$logdir/calls")" == "$calls" ]] || { cat "$logdir/calls"; return 1; }
  printf 'PASS %s\n' "$scenario"
}
run_case download_fail 0 first:update,first:download,second:update,second:download,second:install
run_case update_fail 0 first:update,second:update,second:download,second:install
run_case third 0 first:update,first:download,second:update,second:download,original_https:update,original_https:download,original_https:install
run_case trust 100 first:update
run_case bad_hash 100 first:update,first:download
run_case dependency 100 first:update,first:download
run_case dpkg 100 first:update,first:download,first:install
echo SMARTDISH_APT_POLICY_7_CASES_PASS
run_case download_timeout 0 first:update,first:download,second:update,second:download,second:install
run_case timeout_unknown 124 first:update,first:download
run_case timeout_hash 124 first:update,first:download
echo SMARTDISH_APT_POLICY_10_CASES_PASS
