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
selected=""
for i in "${!mirrors[@]}"; do
  mirror="${mirrors[i]}"
  printf 'E_CI_APT_MIRROR_ATTEMPT=%s\n' "$mirror"
  for j in "${!sources[@]}"; do
    sed -E "s@https?://(archive|security)\\.ubuntu\\.com/ubuntu([/[:space:]]|$)@${mirror}\\2@g" "$backup/$((j+1))" > "${sources[j]}"
  done
  if timeout 240 apt-get "${opts[@]}" -o APT::Update::Error-Mode=any update 2>&1 | tee "$logdir/apt_update_$((i+1)).log"; then
    selected="$mirror"; break
  fi
done
if [[ -z "$selected" ]]; then echo E_CI_APT_ALL_MIRRORS_FAILED >&2; exit 100; fi
printf '%s\n' "$selected" | tee "$logdir/apt_selected_mirror.txt"
timeout 600 apt-get "${opts[@]}" install -y --no-install-recommends "$@" 2>&1 | tee "$logdir/apt_install.log"
printf 'E_CI_APT_INSTALL_PASS=%s\n' "$selected"
