#!/usr/bin/env bash
# GitHub-hosted CI only. No user WSL, credentials, private models, or product bytes in runtime image.
set -Eeuo pipefail
[[ "${GITHUB_ACTIONS:-}" == true && "${CI:-}" == true && -z "${WSL_DISTRO_NAME:-}" ]] || { echo E_CI_RUNTIME_SCOPE; exit 2; }
[[ "${GITHUB_SHA:-}" =~ ^[0-9a-f]{40}$ && "${GITHUB_RUN_ID:-}" =~ ^[0-9]+$ ]] || { echo E_CI_RUNTIME_ID; exit 2; }
[[ "$(git rev-parse HEAD)" == "$GITHUB_SHA" ]] || { echo E_CI_RUNTIME_SOURCE_DRIFT; exit 2; }
BASE="ros:jazzy-ros-base-noble@sha256:5147d3ae250ce754afd399f6bfec15b33dd4e473ca357e30432a3182031bfad6"
TAG="smartdish-e-ci-runtime:$GITHUB_SHA"
MODE="${1:-}"
ROOT="$(pwd -P)"
PKGS=(git cmake g++ make ros-jazzy-gz-sim-vendor ros-jazzy-gz-plugin-vendor ros-jazzy-gz-transport-vendor ros-jazzy-gz-msgs-vendor python3-colcon-common-extensions python3-pytest python3-yaml python3-pil python3-numpy python3-scipy xvfb xauth mesa-utils ros-jazzy-ros-gz ros-jazzy-nav2-bringup ros-jazzy-navigation2 ros-jazzy-robot-state-publisher ros-jazzy-tf2-ros python3-tk)
PACKAGE_CMD='dpkg-query -W -f="\${binary:Package}\t\${Version}\n" | LC_ALL=C sort'
if [[ "$MODE" == prepare ]]; then
  EVD="$ROOT/generated/e_ci_runtime_evidence"; BUNDLE="$ROOT/generated/e_ci_runtime_bundle"
  mkdir -p "$EVD" "$BUNDLE"
  printf '%s\n' "$BASE" > "$BUNDLE/base_ref.txt"
  printf '%s\n' "$GITHUB_SHA" > "$BUNDLE/source_sha.txt"
  printf '%s\n' "$GITHUB_RUN_ID" > "$BUNDLE/run_id.txt"
  NAME="smartdish-e-deps-${GITHUB_RUN_ID}-${GITHUB_RUN_ATTEMPT:-1}"
  trap 'docker rm -f "$NAME" >/dev/null 2>&1 || true' EXIT
  docker pull --platform linux/amd64 "$BASE" 2>&1 | tee "$EVD/pull.log"
  test "$(docker image inspect --format '{{.Os}}/{{.Architecture}}' "$BASE")" = linux/amd64
  docker image inspect --format '{{.Id}} {{json .RepoDigests}}' "$BASE" > "$EVD/base_image.txt"
  # Only the installer and evidence mount. No repository checkout, tokens or secrets inside this container.
  docker run --platform linux/amd64 --name "$NAME" --network host --entrypoint /bin/bash \
    -e GITHUB_ACTIONS=true -e SMARTDISH_CI_APT_LOG_DIR=/evidence \
    -v "$ROOT/scripts/smartdish_e_ci_apt.sh:/ci/apt.sh:ro" \
    -v "$ROOT/scripts/smartdish_e_ci_apt_policy.sh:/ci/smartdish_e_ci_apt_policy.sh:ro" -v "$EVD:/evidence" \
    "$BASE" -Eeuo pipefail -c '
      bash /ci/apt.sh "$@"
      dpkg-query -W -f="\${binary:Package}\t\${Version}\n" | LC_ALL=C sort > /evidence/packages.tsv
      apt-get clean
      rm -rf /var/lib/apt/lists/*
    ' _ "${PKGS[@]}" 2>&1 | tee "$EVD/install_console.log"
  docker commit "$NAME" "$TAG" | tee "$EVD/commit_image.txt"
  docker image inspect --format '{{.Id}}' "$TAG" > "$BUNDLE/image_id.txt"
  grep -Eq '^sha256:[a-f0-9]{64}$' "$BUNDLE/image_id.txt"
  # Demonstrate the package inventory can be read from the committed image without networking.
  docker run --rm --network none --entrypoint /bin/bash "$TAG" -Eeuo pipefail -c "$PACKAGE_CMD" > "$BUNDLE/packages.tsv"
  cmp "$EVD/packages.tsv" "$BUNDLE/packages.tsv"
  test -s "$BUNDLE/packages.tsv"
  docker save "$TAG" | gzip -1 > "$BUNDLE/runtime.tar.gz"
  (cd "$BUNDLE" && sha256sum runtime.tar.gz image_id.txt base_ref.txt packages.tsv source_sha.txt run_id.txt > SHA256SUMS)
  # packages.tsv was written by container root; cmp above already proves identical bytes.
  cp "$BUNDLE"/{SHA256SUMS,image_id.txt,base_ref.txt,source_sha.txt,run_id.txt} "$EVD/"
  (cd "$EVD" && grep -v "  runtime.tar.gz$" SHA256SUMS | sha256sum --strict -c -)
  echo E_CI_RUNTIME_PREPARED="$(cat "$BUNDLE/image_id.txt")"
elif [[ "$MODE" == cold ]]; then
  [[ "${SMARTDISH_E_COLD_SLOT:-}" =~ ^[123]$ ]] || { echo E_CI_RUNTIME_SLOT; exit 2; }
  BUNDLE="$ROOT/received_runtime"
  EVD="$ROOT/generated/a04_live"; mkdir -p "$EVD/ci_runtime"
  printf '%s\n' "$GITHUB_SHA" > "$EVD/source_sha.txt"
  printf '%s\n' "$SMARTDISH_E_COLD_SLOT" > "$EVD/cold_slot.txt"
  (cd "$BUNDLE" && sha256sum --strict -c SHA256SUMS)
  test "$(cat "$BUNDLE/source_sha.txt")" = "$GITHUB_SHA"
  test "$(cat "$BUNDLE/run_id.txt")" = "$GITHUB_RUN_ID"
  test "$(cat "$BUNDLE/base_ref.txt")" = "$BASE"
  grep -Eq '^sha256:[a-f0-9]{64}$' "$BUNDLE/image_id.txt"
  docker load -i "$BUNDLE/runtime.tar.gz"
  test "$(docker image inspect --format '{{.Id}}' "$TAG")" = "$(cat "$BUNDLE/image_id.txt")"
  test "$(docker image inspect --format '{{.Os}}/{{.Architecture}}' "$TAG")" = linux/amd64
  docker run --rm --network none --entrypoint /bin/bash "$TAG" -Eeuo pipefail -c "$PACKAGE_CMD" | cmp - "$BUNDLE/packages.tsv"
  cp "$BUNDLE"/{SHA256SUMS,image_id.txt,base_ref.txt,packages.tsv,source_sha.txt,run_id.txt} "$EVD/ci_runtime/"
  # Official upstream checkout is pinned and fetched on the host, not during apt/mission.
  UP_PIN=45633014a14e8f438495b532a723e4ad45cbbd31
  UP=src/upstream/turtlebot3_simulations
  mkdir -p "$UP"
  git init -q "$UP"
  git -C "$UP" remote add origin https://github.com/ROBOTIS-GIT/turtlebot3_simulations.git
  git -C "$UP" fetch -q --depth=1 origin "$UP_PIN"
  git -C "$UP" checkout -q --detach FETCH_HEAD
  test "$(git -C "$UP" rev-parse HEAD)" = "$UP_PIN"
  printf '%s\n' "$UP_PIN" > "$EVD/upstream_sha.txt"
  NAME="smartdish-e-cold-${GITHUB_RUN_ID}-${GITHUB_RUN_ATTEMPT:-1}-$SMARTDISH_E_COLD_SLOT"
  # Same image ID, distinct fresh container + distinct job/partition, no apt inside cold runs.
  DOMAIN=197; DISCOVERY=SUBNET
  if [[ "${SMARTDISH_E_MVP_OFF_BASELINE:-0}" == 1 ]]; then
    [[ "${GITHUB_REF_NAME:-}" == feat/smartdish-mvp-runtime-lightweight && "${SMARTDISH_E_MVP_PROFILE:-}" == MVP_LIGHT && "$SMARTDISH_E_COLD_SLOT" == 1 ]] || exit 2
    DOMAIN=198; DISCOVERY=LOCALHOST
  fi
  docker run --rm --name "$NAME" --entrypoint /bin/bash \
    -v "$ROOT:/work" -w /work \
    -e GITHUB_ACTIONS=true -e CI=true -e GITHUB_RUN_ID -e GITHUB_RUN_ATTEMPT -e GITHUB_SHA \
    -e GITHUB_REF_NAME -e SMARTDISH_E_MVP_PROFILE -e SMARTDISH_E_MVP_OFF_BASELINE -e SMARTDISH_E_MVP_ECM_SCREEN -e SMARTDISH_E_MVP_QA_COMPACT \
    -e GITHUB_WORKSPACE=/work -e RESTAURANT_ROOT=/work -e SMARTDISH_E_COLD_SLOT -e SMARTDISH_E_STRESS_PROFILE \
    -e ROS_DOMAIN_ID="$DOMAIN" -e ROS_AUTOMATIC_DISCOVERY_RANGE="$DISCOVERY" -e GZ_PARTITION="smartdish_a04_e_${GITHUB_RUN_ID}_cold_${SMARTDISH_E_COLD_SLOT}_motion" \
    -e LIBGL_ALWAYS_SOFTWARE=1 -e GALLIUM_DRIVER=llvmpipe -e LP_NUM_THREADS=2 -e QT_QPA_PLATFORM=xcb \
    "$TAG" scripts/smartdish_e_ci_cold_run.sh
else
  echo E_CI_RUNTIME_MODE_REQUIRED; exit 2
fi
