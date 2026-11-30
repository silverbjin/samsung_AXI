#!/usr/bin/env bash
# Called only after exact remote, detached HEAD, clean tracked tree and runner bytes checked.
# Fetch missing ancestry only, never reset/checkout a different HEAD.
smartdish_owner_history() {
  local work="$1" pin="$2" base="$3"
  [[ "$pin" =~ ^[0-9a-f]{40}$ && "$base" =~ ^[0-9a-f]{40}$ ]] || return 2
  [[ "$(git -C "$work" rev-parse HEAD)" == "$pin" && -z "$(git -C "$work" status --porcelain --untracked-files=no)" ]] || return 2
  if ! git -C "$work" merge-base --is-ancestor "$base" "$pin" 2>/dev/null; then
    if [[ "$(git -C "$work" rev-parse --is-shallow-repository)" == true ]]; then
      git -C "$work" fetch -q --unshallow --no-tags origin "$pin" || return 2
    fi
  fi
  git -C "$work" merge-base --is-ancestor "$base" "$pin" || { echo E_OWNER_L2_PIN_NOT_ANCESTOR;return 2; }
  [[ "$(git -C "$work" rev-parse HEAD)" == "$pin" && -z "$(git -C "$work" status --porcelain --untracked-files=no)" ]] || { echo E_OWNER_HISTORY_HEAD_DRIFT;return 2; }
  echo E_OWNER_L2_ANCESTRY_VERIFIED
}
