#!/usr/bin/env bash
# GitHub disposable ROS container only. Preserve signed archive trust and all suites/components.
set -Eeuo pipefail
if [[ "${GITHUB_ACTIONS:-}" != true || "$(id -u)" != 0 || ! -f /.dockerenv || $# -eq 0 ]]; then
  echo E_CI_APT_CONTAINER_SCOPE_REQUIRED >&2; exit 2
fi
logdir="${SMARTDISH_CI_APT_LOG_DIR:-generated/ci_apt}"
mkdir -p "$logdir"
test -s /etc/ssl/certs/ca-certificates.crt
backup="$(mktemp -d)"
trap 'rm -rf -- "$backup"' EXIT
sources=()
for source in /etc/apt/sources.list /etc/apt/sources.list.d/*.list /etc/apt/sources.list.d/*.sources; do
  if [[ -f "$source" ]] && grep -Eq 'https?://(archive|security)\.ubuntu\.com/ubuntu([/[:space:]]|$)' "$source"; then
    sources+=("$source")
    cp -- "$source" "$backup/${#sources[@]}"
  fi
done
if (( ${#sources[@]} == 0 )); then echo E_CI_APT_UBUNTU_SOURCE_DRIFT >&2; exit 2; fi
opts=(-o Acquire::Retries=1 -o Acquire::http::Timeout=20 -o Acquire::https::Timeout=20 -o Acquire::https::Verify-Peer=true -o Acquire::https::Verify-Host=true -o Acquire::AllowInsecureRepositories=false -o Acquire::Check-Valid-Until=true)
# Preserve original Noble pockets and signed-by settings; ROS repository is untouched.
mirrors=(https://mirrors.edge.kernel.org/ubuntu https://us.archive.ubuntu.com/ubuntu)
# Only the existing trusted mirror allowlist may be reordered for a diagnosed CI failure.
case "${SMARTDISH_CI_APT_MIRROR_ORDER:-default}" in
  default) ;;
  us_first) mirrors=(https://us.archive.ubuntu.com/ubuntu https://mirrors.edge.kernel.org/ubuntu) ;;
  *) echo E_CI_APT_MIRROR_ORDER_INVALID >&2; exit 2 ;;
esac
# Fall back to the original signed Ubuntu hosts over HTTPS only. Preserve suites,
# components, Signed-By and original archive/security distinction.
mirrors+=(original_https)
prepare_mirror() {
  local mirror="$1" j
  for j in "${!sources[@]}"; do
    if [[ "$mirror" == original_https ]]; then
      sed -E 's@http://(archive|security)\.ubuntu\.com/ubuntu([/[:space:]]|$)@https://\1.ubuntu.com/ubuntu\2@g' "$backup/$((j+1))" > "${sources[j]}"
    else
      sed -E "s@https?://(archive|security)\\.ubuntu\\.com/ubuntu([/[:space:]]|$)@${mirror}\\2@g" "$backup/$((j+1))" > "${sources[j]}"
    fi
  done
}
source "$(dirname "${BASH_SOURCE[0]}")/smartdish_e_ci_apt_policy.sh"
smartdish_apt_acquire "$@"
