#!/usr/bin/env bash
# Source-only policy. Caller provides fixed allowlisted mirrors, apt opts,
# logdir and prepare_mirror; no host access or trust changes here.
smartdish_apt_trust_error() {
  grep -Eiq 'NO_PUBKEY|EXPKEYSIG|BADSIG|not signed|invalid signature|signature verification|Hash Sum mismatch|unauthenticated|certificate verification failed|certificate is NOT trusted|certificate verification error|does not have a Release file' "$1"
}
smartdish_apt_fetch_failure() {
  local log="$1" rc="${2:-100}"
  if smartdish_apt_trust_error "$log" || grep -Eiq 'dpkg: error|Sub-process /usr/bin/dpkg returned|held broken packages|unmet dependencies|Unable to correct problems|No space left on device|Permission denied' "$log"; then
    return 1
  fi
  if grep -Eq 'Failed to fetch|Unable to fetch some archives|Could not connect|connection timed out|Could not wait for server fd|Temporary failure resolving' "$log"; then
    return 0
  fi
  # timeout(1) may terminate before apt prints its final error. Only a
  # download-only exit124 with observed acquisition and ignored fetches
  # may advance to the next bounded mirror; unknown stalls fail closed.
  [[ "$rc" == 124 ]] && grep -Eq '^Get:[0-9]+ ' "$log" && grep -Eq '^Ign:[0-9]+ ' "$log"
}
smartdish_apt_acquire() {
  local i mirror selected="" rc
  for i in "${!mirrors[@]}"; do
    mirror="${mirrors[i]}"
    printf 'E_CI_APT_MIRROR_ATTEMPT=%s\n' "$mirror"
    prepare_mirror "$mirror"
    if ! timeout 240 apt-get "${opts[@]}" -o APT::Update::Error-Mode=any update 2>&1 | tee "$logdir/apt_update_$((i+1)).log"; then
      if smartdish_apt_trust_error "$logdir/apt_update_$((i+1)).log"; then
        echo E_CI_APT_TRUST_FAILURE >&2; return 100
      fi
      continue
    fi
    # Acquisition must finish before invoking dpkg. A failed download can
    # switch mirrors without repeating a partial package installation.
    if timeout 600 apt-get "${opts[@]}" install -y --no-install-recommends --download-only "$@" 2>&1 | tee "$logdir/apt_download_$((i+1)).log"; then
      selected="$mirror"; break
    else
      rc=$?
      if smartdish_apt_fetch_failure "$logdir/apt_download_$((i+1)).log" "$rc"; then
        printf 'E_CI_APT_DOWNLOAD_MIRROR_FAILOVER=%s\n' "$mirror"
        continue
      fi
      echo E_CI_APT_DOWNLOAD_NONNETWORK_FAILURE >&2
      return "$rc"
    fi
  done
  if [[ -z "$selected" ]]; then echo E_CI_APT_ALL_MIRRORS_FAILED >&2; return 100; fi
  printf '%s\n' "$selected" | tee "$logdir/apt_selected_mirror.txt"
  # Never hide actual package installation failure by changing mirrors.
  if timeout 600 apt-get "${opts[@]}" install -y --no-install-recommends --no-download "$@" 2>&1 | tee "$logdir/apt_install.log"; then
    printf 'E_CI_APT_INSTALL_PASS=%s\n' "$selected"
  else
    rc=$?; echo E_CI_APT_INSTALL_FAILURE >&2; return "$rc"
  fi
}
