#!/usr/bin/env bash
# Exact-SHA WSL2 Owner product candidate. No CI spoofing, no automatic staff approval, no torch install.
set -Eeuo pipefail
MODE="${1:---run}"
MVP_ACCEPT=""
if [[ ${SMARTDISH_E_MVP_OFF_ACCEPTANCE_PROFILE+x} ]]; then
  [[ "$MODE" == --off-test && "$SMARTDISH_E_MVP_OFF_ACCEPTANCE_PROFILE" == MVP_OFF_ACCEPTANCE_V1 && $# -eq 1 ]] || { echo MVP_OFF_ACCEPTANCE_MODE_DENIED;exit 2; }
  MVP_ACCEPT=1
  [[ -z "${SMARTDISH_E_SENTINELX_DEV_OFF+x}${SMARTDISH_E_MVP_OWNER_ECM_DIAG+x}${SMARTDISH_MVP_I3_LIVE_ROUTE+x}${SMARTDISH_QW_P3_PHASE+x}${SMARTDISH_C_V1_CHECKPOINT+x}" ]] || { echo MVP_OFF_ACCEPTANCE_CONFLICT;exit 2; }
  LOCK="$HOME/.local/state/smartdish-rtf-stage-evidence/delegated-d.lock"
  [[ -f "$LOCK" && ! -L "$LOCK" ]] || { echo MVP_OWNER_LOCK_MISSING;exit 2; }
  exec 7<"$LOCK"
  flock -n -x 7 || { echo MVP_OWNER_LOCK_BUSY;exit 2; }
fi
[[ $# -le 1 && "$MODE" =~ ^--(preflight|run|integration-test|off-test)$ ]] || { echo E_OWNER_BAD_MODE; exit 2; }
P3="${SMARTDISH_QW_P3_PHASE:-}"
MVP_DIAG="${SMARTDISH_E_MVP_OWNER_ECM_DIAG:-}"
if [[ -n "$MVP_DIAG" ]]; then
  [[ "$MVP_DIAG" == 1 && "$MODE" == --off-test && -z "$P3" ]] || { echo MVP_OWNER_DIAG_SCOPE;exit 2; }
  LOCK="$HOME/.local/state/smartdish-rtf-stage-evidence/delegated-d.lock"
  [[ -f "$LOCK" && ! -L "$LOCK" ]] || { echo MVP_OWNER_LOCK_MISSING;exit 2; }
  exec 7<"$LOCK"
  flock -n -x 7 || { echo MVP_OWNER_LOCK_BUSY;exit 2; }
fi
if [[ -n "$P3" ]]; then
  [[ "$MODE" == --off-test ]] || { echo P3_RUNTIME_SCOPE_DENIED;exit 2; }
  if [[ "$P3" == NO_GOAL ]]; then
    [[ -z "${SMARTDISH_QW_P3_ARM:-}" && -z "${SMARTDISH_QW_P3_RELEASE_JOIN:-}" ]] || { echo P3_RUNTIME_SCOPE_DENIED;exit 2; }
  elif [[ "$P3" == ROUTE ]]; then
    [[ "${SMARTDISH_QW_P3_ARM:-}" =~ ^(B1_LOADED|A1_EMPTY|A2_EMPTY|B2_LOADED)$ && "${SMARTDISH_QW_P3_RELEASE_JOIN:-}" =~ ^[0-9a-f]{40}$ ]] || { echo P3_RUNTIME_SCOPE_DENIED;exit 2; }
  else echo P3_RUNTIME_SCOPE_DENIED;exit 2
  fi
  LOCK="$HOME/.local/state/smartdish-rtf-stage-evidence/delegated-d.lock"
  [[ -f "$LOCK" && ! -L "$LOCK" ]] || { echo P3_OWNER_LOCK_MISSING;exit 2; }
  exec 7<"$LOCK"
  flock -n -x 7 || { echo P3_OWNER_LOCK_BUSY;exit 2; }
fi
PIN="${SMARTDISH_E_SOURCE_SHA:-}"
L2_PIN=28dd5150b96ae842bebab1cd2ee1a3ce78cc4a33
UP_PIN=45633014a14e8f438495b532a723e4ad45cbbd31
CHECKPOINT="${SMARTDISH_C_V1_CHECKPOINT:-}"
[[ "$PIN" =~ ^[0-9a-f]{40}$ ]] || { echo E_OWNER_PIN_REQUIRED; exit 2; }
[[ "${SMARTDISH_E_OWNER_RELEASE_SHA:-}" == "$PIN" ]] || { echo E_OWNER_EXPLICIT_RELEASE_PIN_REQUIRED;exit 2; }
export SMARTDISH_E_MODEL_MODE=private
if [[ "$MODE" == --off-test ]]; then
  [[ "${SMARTDISH_E_OWNER_RELEASE_SHA:-}" == "$PIN" ]] || { echo E_OWNER_OFF_EXPLICIT_RELEASE_PIN_REQUIRED;exit 2; }
  export SMARTDISH_E_MODEL_MODE=off
  CHECKPOINT=""
  unset SMARTDISH_C_V1_CHECKPOINT SMARTDISH_E_C_SITE_PACKAGES SMARTDISH_E_FIXTURE_SHA
elif [[ "$MODE" == --integration-test ]]; then
  export SMARTDISH_E_MODEL_MODE=fixture
else
  [[ "$CHECKPOINT" = /* && -f "$CHECKPOINT" && ! -L "$CHECKPOINT" ]] || { echo E_OWNER_PRIVATE_CHECKPOINT_REQUIRED;exit 2; }
fi
[[ -n "${WSL_DISTRO_NAME:-}" && -z "${GITHUB_ACTIONS:-}" && "${CI:-}" != true && -t 0 && -r /dev/tty && -w /dev/tty && -n "${DISPLAY:-}" ]] || { echo E_OWNER_WSL2_TTY_GUI_REQUIRED; exit 2; }
grep -qi microsoft /proc/sys/kernel/osrelease || { echo E_OWNER_WSL_KERNEL_REQUIRED; exit 2; }
. /etc/os-release
[[ "$ID" == ubuntu && "$VERSION_ID" == 24.04 ]] || { echo E_OWNER_UBUNTU_2404_REQUIRED; exit 2; }
WORK="$HOME/samsung_AXI_e_product_recovery/$PIN"
case "$(realpath -m "$WORK")" in /mnt/*) echo E_OWNER_EXT4_REQUIRED;exit 2;; esac
if [[ "$MODE" != --integration-test && "$MODE" != --off-test ]]; then
  case "$(realpath "$CHECKPOINT")" in "$(realpath -m "$WORK")"/*) echo E_OWNER_MODEL_MUST_STAY_OUTSIDE_REPO;exit 2;; esac
fi
REPO=https://github.com/silverbjin/samsung_AXI.git
RUNNER="$(realpath "${BASH_SOURCE[0]}")"
export GIT_TERMINAL_PROMPT=0
if [[ ! -e "$WORK" ]]; then
  mkdir -p "$WORK"
  git -C "$WORK" init -q
  git -C "$WORK" remote add origin "$REPO"
  git -C "$WORK" fetch -q --no-tags origin "$PIN"
  git -C "$WORK" checkout -q --detach FETCH_HEAD
fi
[[ -d "$WORK/.git" && "$(git -C "$WORK" remote get-url origin)" == "$REPO" ]] || { echo E_OWNER_REPO_ORIGIN;exit 2; }
[[ "$(git -C "$WORK" rev-parse HEAD)" == "$PIN" && -z "$(git -C "$WORK" status --porcelain --untracked-files=no)" ]] || { echo E_OWNER_PIN_DRIFT_NO_RESET;exit 2; }
cd "$WORK"
if [[ -n "${SMARTDISH_P4_NATIVE_MODE:-}" ]]; then
  [[ "$MODE" == --off-test && "${SMARTDISH_P4_NATIVE_RELEASE:-}" =~ ^[0-9a-f]{40}$ ]] || exit 2
  [[ "$P3" == NO_GOAL || ( "$P3" == ROUTE && "${SMARTDISH_QW_P4_FACTOR:-}" == NATIVE_SENSOR_CONTACT && "${SMARTDISH_QW_P3_ARM:-}" == B1_LOADED && "$SMARTDISH_P4_NATIVE_RELEASE" == "${SMARTDISH_QW_P3_RELEASE_JOIN:-}" ) ]] || exit 2
  git fetch -q --no-tags origin "$SMARTDISH_P4_NATIVE_RELEASE"
fi
cmp -s "$RUNNER" scripts/smartdish_e_product_owner_once.sh || { echo E_OWNER_RUNNER_BYTES_MISMATCH;exit 2; }
if [[ -n "$MVP_DIAG" ]]; then
  PYTHONPATH="$WORK/scripts" /usr/bin/python3 -c 'import os;from pathlib import Path;from smartdish_mvp_owner_ecm_diag import selected,release;assert selected(os.environ);release(Path.cwd(),os.environ["SMARTDISH_E_SOURCE_SHA"])' || exit 2
fi
if [[ -n "$MVP_ACCEPT" ]]; then
  /usr/bin/python3 scripts/smartdish_mvp_off_acceptance_profile.py --repo "$WORK" --entry-pin "$PIN" || exit 2
  export SMARTDISH_E_RTF80_OWNER_NATIVE_RECORDER=1 SMARTDISH_E_RTF80_OWNER_NATIVE_CONTACT=1 SMARTDISH_E_RTF05_OFFLINE_TF=1 SMARTDISH_E_RTF07_PASSIVE_RVIZ=1 SMARTDISH_E_QW02_RVIZ_FPS=10
  export GALLIUM_DRIVER=d3d12 MESA_D3D12_DEFAULT_ADAPTER_NAME=NVIDIA SMARTDISH_E_EXPECT_GPU=NVIDIA
fi
source scripts/smartdish_e_owner_pin_history.sh
smartdish_owner_history "$WORK" "$PIN" "$L2_PIN"
echo "E_OWNER_SOURCE_SHA=$PIN"
echo "E_OWNER_CI_L2_BASELINE=$L2_PIN"
RUN="$(date -u +%Y%m%dT%H%M%SZ)-$$"
if [[ -n "$MVP_ACCEPT" && "${SMARTDISH_E_MVP_OFF_SENTINELX_DELEGATED:-}" == 1 ]]; then
  RUN="$(PYTHONPATH="$WORK/scripts" /usr/bin/python3 -c 'import os;from smartdish_mvp_off_acceptance_profile import release_row,require_operator; r=release_row(".",os.environ["SMARTDISH_E_SOURCE_SHA"]);require_operator(r,os.environ);print(r["delegated_run_id"])')"
fi
if [[ -n "${SMARTDISH_E_DIAGNOSTIC_RUN_ID:-}" ]]; then
  [[ "$SMARTDISH_E_DIAGNOSTIC_RUN_ID" =~ ^[0-9]{8}T[0-9]{6}Z-[0-9]+$ ]] || { echo E_OWNER_BAD_DIAGNOSTIC_RUN_ID;exit 2; }
  RUN="$SMARTDISH_E_DIAGNOSTIC_RUN_ID"
fi
EVD="$HOME/.local/state/smartdish-e-product/$PIN/runs/$RUN"
ROOT="$EVD/a04_live"
mkdir -p "$(dirname "$EVD")";mkdir "$EVD";mkdir "$ROOT"
printf '%s\n' "$PIN" > "$ROOT/source_sha.txt"
printf '%s\n' "$UP_PIN" > "$ROOT/upstream_sha.txt"
export SMARTDISH_E_SOURCE_SHA="$PIN" SMARTDISH_E_OWNER_PRODUCT_RUN="$RUN"
export ROS_DOMAIN_ID="$((80+$$%100))" GZ_PARTITION="smartdish_a04_owner_$RUN" ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST
export RESTAURANT_ROOT="$WORK" TURTLEBOT3_MODEL=waffle_pi PYTHONNOUSERSITE=1
unset PYTHONOPTIMIZE
STARTED=0
finish() {
  rc=$?
  trap - EXIT INT TERM
  set +e
  if [[ "$STARTED" == 1 ]]; then
    /usr/bin/python3 scripts/smartdish_e_product_supervisor.py --owner --cleanup-only --report "$ROOT/archive_cleanup.json"
    if [[ $? != 0 ]]; then echo E_OWNER_RESIDUAL_PROCESS_ARCHIVE_BLOCKED; exit 2; fi
  fi
  printf 'source_sha=%s\nmode=%s\nexit_code=%s\nrun_id=%s\nhost=%s\n' "$PIN" "$MODE" "$rc" "$RUN" "$(hostname)" > "$ROOT/runner_receipt.txt"
  (cd "$ROOT" && find . -type f ! -name SHA256SUMS -print0 | sort -z | xargs -0 -r sha256sum > SHA256SUMS)
  if [[ $? != 0 ]] || ! tar -C "$EVD" -czf "$EVD/a04-live.tar.gz.tmp" a04_live || ! mv "$EVD/a04-live.tar.gz.tmp" "$EVD/a04-live.tar.gz" || ! sha256sum "$EVD/a04-live.tar.gz" > "$EVD/a04-live.tar.gz.sha256.tmp" || ! mv "$EVD/a04-live.tar.gz.sha256.tmp" "$EVD/a04-live.tar.gz.sha256"; then
    echo E_OWNER_ARCHIVE_FAILED; exit 2
  fi
  echo "E_OWNER_EVIDENCE=$EVD/a04-live.tar.gz"
  cat "$EVD/a04-live.tar.gz.sha256"
  if [[ -n "$MVP_DIAG" && "$rc" == 0 ]]; then
    /usr/bin/python3 scripts/smartdish_mvp_owner_ecm_review.py --tar "$EVD/a04-live.tar.gz" --sidecar "$EVD/a04-live.tar.gz.sha256" --repo "$WORK" --source-sha "$PIN" --run-id "$RUN" --out "$EVD/mvp_native_rtf.json"
    rc=$?
    echo MVP_OWNER_NATIVE_RTF_REVIEW="$EVD/mvp_native_rtf.json";echo MVP_OWNER_ACCEPTANCE=HOLD
  elif [[ "$MODE" != --preflight && "$rc" == 0 && -z "$P3" ]]; then
    /usr/bin/python3 scripts/smartdish_e_arch_owner_review.py --mode "$SMARTDISH_E_MODEL_MODE" --tar "$EVD/a04-live.tar.gz" \
      --sidecar "$EVD/a04-live.tar.gz.sha256" --repo "$WORK" --out "$EVD/qa" --source-sha "$PIN" --run-id "$RUN" 2>&1 | tee "$EVD/qa_console.log"
    qrc=${PIPESTATUS[0]}
    mkdir -p "$EVD/qa"
    cp "$EVD/qa_console.log" "$EVD/qa/qa_console.log" || { echo E_OWNER_QA_LOG_COPY_FAILED;exit 3; }
    if ! (cd "$EVD/qa" && find . -type f ! -name SHA256SUMS -print0 | sort -z | xargs -0 -r sha256sum > SHA256SUMS) ||
       ! tar -C "$EVD" -czf "$EVD/qa.tar.gz.tmp" qa || ! mv "$EVD/qa.tar.gz.tmp" "$EVD/qa.tar.gz" ||
       ! sha256sum "$EVD/qa.tar.gz" > "$EVD/qa.tar.gz.sha256"; then echo E_OWNER_QA_ARCHIVE_FAILED;exit 3;fi
    echo "E_OWNER_QA_ARCHIVE=$EVD/qa.tar.gz"
    if [[ "$qrc" != 0 ]]; then echo E_OWNER_INDEPENDENT_QA_HOLD; exit 3; fi
    if [[ "$MODE" == --off-test ]]; then echo E_OWNER_WSL2_AI_OFF_CANDIDATE_REVIEW_REQUIRED; elif [[ "$MODE" == --integration-test ]]; then echo E_WSL2_SYNTHETIC_INTEGRATION_CANDIDATE_REVIEW_REQUIRED; else echo E_OWNER_WSL2_PRODUCT_L3_CANDIDATE_REVIEW_REQUIRED; fi
    echo "E_OWNER_QA=$EVD/qa/e_independent_qa.json"
  fi
  exit "$rc"
}
trap finish EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
if [[ "$MODE" != --preflight ]]; then
  glxinfo -B > "$ROOT/renderer.log" 2>&1 || { echo E_OWNER_RENDERER_UNAVAILABLE;exit 2; }
  grep -Eq 'Accelerated:[[:space:]]+yes' "$ROOT/renderer.log" || { echo E_OWNER_GPU_ACCELERATION_UNPROVEN;exit 2; }
  if grep -Eiq 'OpenGL renderer string:.*(llvmpipe|softpipe|swrast|software rasterizer)' "$ROOT/renderer.log"; then echo E_OWNER_SOFTWARE_RENDERER_BLOCKED;exit 2; fi
  if [[ -n "${SMARTDISH_E_EXPECT_GPU:-}" ]]; then
    [[ "$SMARTDISH_E_EXPECT_GPU" =~ ^(NVIDIA|Intel|AMD)$ ]] || { echo E_OWNER_BAD_EXPECT_GPU;exit 2; }
    grep -Ei 'OpenGL renderer string:' "$ROOT/renderer.log" | grep -Fi "$SMARTDISH_E_EXPECT_GPU" >/dev/null || { echo E_OWNER_GPU_SELECTION_MISMATCH;exit 2; }
  fi
  hostname > "$ROOT/host.txt"
fi
[[ -f /opt/ros/jazzy/setup.bash ]] || { echo E_OWNER_ROS_JAZZY_MISSING;exit 2; }
# Never inherit another workspace or inject the C site into A/D/UI.
unset AMENT_PREFIX_PATH COLCON_PREFIX_PATH CMAKE_PREFIX_PATH PYTHONPATH LD_LIBRARY_PATH
set +u
source /opt/ros/jazzy/setup.bash
set -u
for cmd in colcon cmake g++ make flock ros2; do command -v "$cmd" >/dev/null || { echo "E_OWNER_DEPENDENCY_MISSING=$cmd";exit 2; }; done
/usr/bin/python3 -c 'import numpy,scipy,pandas,matplotlib,PIL,yaml,tkinter,rclpy' || { echo E_OWNER_SYSTEM_PYTHON_DEPENDENCIES_MISSING;exit 2; }
for pkg in ros_gz_sim ros_gz_bridge nav2_bringup nav2_msgs robot_state_publisher; do
  ros2 pkg prefix "$pkg" >/dev/null || { echo "E_OWNER_ROS_PACKAGE_MISSING=$pkg";exit 2; }
done
if [[ "$MODE" == --off-test ]]; then
  echo E_OWNER_OFF_SKIP_C_RUNTIME_AND_MODEL
else
C_VENV="$HOME/.venvs/smartdish-c-v1-py312-cpu"
[[ -x "$C_VENV/bin/python" ]] || { echo E_OWNER_EXISTING_C_VENV_REQUIRED;exit 2; }
exec 8>"$HOME/.venvs/.smartdish-c-v1.install.lock"
flock -n -s 8 || { echo E_OWNER_C_VENV_UPDATE_IN_PROGRESS;exit 2; }
/usr/bin/python3 scripts/smartdish_e_c_runtime_guard.py --c-venv "$C_VENV" --ros-python /usr/bin/python3 | tee "$ROOT/c_runtime_guard.log"
export SMARTDISH_E_C_SITE_PACKAGES="$C_VENV/lib/python3.12/site-packages"
if [[ "$MODE" == --integration-test ]]; then
  CHECKPOINT="$EVD/fixture/fixture_resnet18.pt"
  "$C_VENV/bin/python" scripts/smartdish_e_product_fixture_model.py --out "$CHECKPOINT" --report "$ROOT/model_preflight.json"
  export SMARTDISH_E_FIXTURE_SHA="$(sha256sum "$CHECKPOINT" | cut -d' ' -f1)"
else
  /usr/bin/python3 scripts/smartdish_e_owner_model_preflight.py --checkpoint "$CHECKPOINT" --report "$ROOT/model_preflight.json"
fi
fi
UP="$WORK/src/upstream/turtlebot3_simulations"
if [[ ! -e "$UP" ]]; then
  mkdir -p "$UP";git -C "$UP" init -q
  git -C "$UP" remote add origin https://github.com/ROBOTIS-GIT/turtlebot3_simulations.git
  git -C "$UP" fetch -q --depth 1 origin "$UP_PIN";git -C "$UP" checkout -q --detach FETCH_HEAD
fi
[[ "$(git -C "$UP" remote get-url origin)" == https://github.com/ROBOTIS-GIT/turtlebot3_simulations.git && "$(git -C "$UP" rev-parse HEAD)" == "$UP_PIN" && -z "$(git -C "$UP" status --porcelain)" ]] || { echo E_OWNER_UPSTREAM_PIN_DRIFT;exit 2; }
STATE="$HOME/.local/state/smartdish-e-product/$PIN"
mkdir -p "$STATE"
exec 9>"$STATE/build.lock"
flock -n -x 9 || { echo E_OWNER_SAME_PIN_BUILD_BUSY;exit 2; }
cmake -S scripts/smartdish_a04_observer -B "$STATE/observer" 2>&1 | tee "$ROOT/ecm_configure.log"
cmake --build "$STATE/observer" -j2 2>&1 | tee "$ROOT/ecm_build.log"
PLUGIN="$STATE/observer/libsmartdish_a04_observer.so"
sha256sum "$PLUGIN" > "$ROOT/ecm_binary.sha256"
colcon --log-base "$STATE/colcon_log" build --base-paths "$WORK/src" \
  --packages-up-to restaurant_world restaurant_bringup smartdish_robot smartdish_ai smartdish_service \
  --build-base "$STATE/build" --install-base "$STATE/install" 2>&1 | tee "$ROOT/build.log"
set +u
source "$STATE/install/local_setup.bash"
set -u
/usr/bin/python3 scripts/smartdish_e_product_owner_installed.py --root "$WORK" --pin "$PIN" --install-base "$STATE/install" --out "$ROOT/installed_origin.json"
[[ "$(realpath "$(ros2 pkg prefix turtlebot3_gazebo)")" == "$(realpath "$STATE/install/turtlebot3_gazebo")" ]] || { echo E_OWNER_UPSTREAM_INSTALL_DRIFT;exit 2; }
ROBOT="$(ros2 pkg prefix turtlebot3_gazebo)/share/turtlebot3_gazebo/models/turtlebot3_waffle_pi/model.sdf"
PARAMS="$(ros2 pkg prefix nav2_bringup)/share/nav2_bringup/params/nav2_params.yaml"
[[ -f "$ROBOT" && -f "$PARAMS" && -f "$PLUGIN" ]] || { echo E_OWNER_RUNTIME_FILES_MISSING;exit 2; }
LC_ALL=C dpkg-query -W -f='${Package}\t${Version}\n' | LC_ALL=C sort > "$ROOT/owner_packages.tsv"
cp "$ROBOT" "$ROOT/owner_robot_source.sdf"
cp "$PARAMS" "$ROOT/owner_nav2_source.yaml"
/usr/bin/python3 scripts/smartdish_e_arch_owner_manifest.py --root "$ROOT" --repo "$WORK" --source-sha "$PIN" --run-id "$RUN" --mode "$SMARTDISH_E_MODEL_MODE" --observer "$PLUGIN"
echo E_OWNER_PRODUCT_PREFLIGHT_PASS_NO_GOAL
if [[ "$MODE" == --preflight ]]; then exit 0; fi
CONSENT=YES-E-PRODUCT-GO
MODEL_ARGS=(--checkpoint "$CHECKPOINT")
if [[ "$MODE" == --off-test ]]; then
  CONSENT=YES-E-OFF-TEST-GO
  MODEL_ARGS=(--ai-off)
  echo 'Owner AI OFF 실제 통합 검수: T03 수거 시작을 수동으로 수행하십시오. C 모델과 AI 승인은 사용하지 않습니다.'
else
  echo '실제 WSL2 Gazebo 단일 세션을 시작합니다. UI에서 임계값 적용, T03 수거 시작, 신규 RGB 확인 및 직원 승인을 직접 수행하십시오.'
fi
if [[ "$MODE" == --integration-test ]]; then
  CONSENT=YES-E-INTEGRATION-TEST-GO
  echo '합성 모델 통합 검수 전용: 실제 AI 품질/Owner L3 인수 불가.'
fi
# Delegated development run only. The explicit user authorization is entered
# through the original TTY prompt by the bounded SentinelX operator.
if [[ "${SMARTDISH_E_SENTINELX_DEV_OFF:-0}" != 0 ]]; then
  [[ "${SMARTDISH_E_SENTINELX_DEV_OFF}" == 1 && "$MODE" == --off-test &&
     "$EUID" != 0 && "$(hostname | tr '[:upper:]' '[:lower:]')" == desktop-edhhfag &&
     ( ( "$MVP_DIAG" == 1 && ( "${SMARTDISH_E_SENTINELX_OFF_PROFILE:-}" == MVP_ECM_DIAG || "${SMARTDISH_E_SENTINELX_OFF_PROFILE:-}" == MVP_LIGHT_INTEGRATED ) ) ||
     ( "${SMARTDISH_E_RTF80_OWNER_NATIVE_RECORDER:-0}" == 1 &&
     "${SMARTDISH_E_RTF05_OFFLINE_TF:-0}" == 1 &&
     "${SMARTDISH_E_RTF06_TF_INGRESS:-0}" == 1 &&
     "${SMARTDISH_E_RTF07_PASSIVE_RVIZ:-0}" == 1 ) ) ]] || { echo E_SENTINELX_DEV_OFF_SCOPE; exit 2; }
  PYTHONPATH="$WORK/scripts" /usr/bin/python3 -c 'from smartdish_e_sentinelx_off_profile import profile; import os; print("E_SENTINELX_OFF_PROFILE="+profile(os.environ))' || { echo E_SENTINELX_DEV_OFF_SCOPE; exit 2; }
  echo 'E_SENTINELX_DEV_OFF_DELEGATED_TTY; final_owner_acceptance=HOLD'
fi
if [[ -n "$MVP_ACCEPT" && "${SMARTDISH_E_MVP_OFF_SENTINELX_DELEGATED:-}" == 1 ]]; then
  echo E_SENTINELX_A03_DELEGATED_TTY
fi
printf '\n실행 승인 대기: %s 를 입력하고 Enter를 누르십시오.\n' "$CONSENT"
read -r consent </dev/tty
[[ "$consent" == "$CONSENT" ]] || { echo E_OWNER_CONSENT_DENIED;exit 2; }
export SMARTDISH_E_OWNER_CONSENT="$consent"
export SMARTDISH_E_ARCH_OWNER_OBSERVATION=1 SMARTDISH_E_ARCH_LIVE_SHADOW=1 SMARTDISH_E_ARCH_SAFETY_SHADOW=1 SMARTDISH_E_ARCH_NOMINAL_TRANSITION_SHADOW=1
# Only after explicit local GUI/TTY consent. Never enable CI native Contact projection on Owner.
export SMARTDISH_E_PERF_OWNER_CANDIDATE=1 SMARTDISH_E_PERF_SCAN_ISOLATED=1 SMARTDISH_E_PERF_POSE_BRACKET=1 SMARTDISH_E_ARCH_OBSERVATION_STARTUP_GATE=1 SMARTDISH_E_PERF_PROFILE=ACCEPT
unset SMARTDISH_E_ARCH_CONTACT_NATIVE
if [[ "$MODE" == --off-test ]]; then
  export SMARTDISH_E_PERF_NATIVE=1 SMARTDISH_E_RTF80_MEASURE=1
fi
# Experimental opt-in, not enabled by default until isolated and integration qualification.
if [[ "${SMARTDISH_E_RTF80_OWNER_NATIVE_CONTACT:-0}" == 1 ]]; then
  [[ "$MODE" == --off-test ]] || { echo RTF80_NATIVE_OFF_ONLY;exit 2; }
  mkdir "$ROOT/contact_projection"
  cmake -S tests/perf_native_projection -B "$STATE/rtf80_projection" -DCMAKE_BUILD_TYPE=Release > "$ROOT/contact_projection/build.log" 2>&1
  cmake --build "$STATE/rtf80_projection" -j2 >> "$ROOT/contact_projection/build.log" 2>&1
  cp "$STATE/rtf80_projection/libsmartdish_perf_projection.so" "$ROOT/contact_projection/libsmartdish_perf_projection.so"
elif [[ "${SMARTDISH_E_RTF80_OWNER_NATIVE_CONTACT:-0}" != 0 ]]; then
  echo RTF80_NATIVE_FLAG_INVALID;exit 2
fi
if [[ "${SMARTDISH_E_RTF80_OWNER_NATIVE_RECORDER:-0}" == 1 ]]; then
  [[ "$MODE" == --off-test ]] || { echo RTF04_NATIVE_OFF_ONLY;exit 2; }
  mkdir "$ROOT/native_recorder"
  cmake -S tests/rtf80_native_spool -B "$STATE/rtf04_native" -DCMAKE_BUILD_TYPE=Release > "$ROOT/native_recorder/build.log" 2>&1
  cmake --build "$STATE/rtf04_native" --target rtf04_native_protocol -j2 >> "$ROOT/native_recorder/build.log" 2>&1
  cp "$STATE/rtf04_native/rtf04_native_protocol" "$ROOT/native_recorder/rtf04_native_protocol"
elif [[ "${SMARTDISH_E_RTF80_OWNER_NATIVE_RECORDER:-0}" != 0 ]]; then
  echo RTF04_NATIVE_FLAG_INVALID;exit 2
fi
if [[ -n "$P3" || -n "$MVP_DIAG" || -n "$MVP_ACCEPT" ]]; then
  /usr/bin/python3 -c 'import sys;sys.path.insert(0,"scripts");from smartdish_qw02_auto_sensor_route import idle;sys.exit(0 if idle() else 2)' || { echo P3_OTHER_SIM_PRESENT;exit 2; }
fi
if [[ -n "${SMARTDISH_MVP_I3_LIVE_NO_GOAL:-}" || -n "${SMARTDISH_MVP_I3_LIVE_ROUTE:-}" || -n "$MVP_ACCEPT" ]]; then
  [[ "$MODE" == --off-test && -z "${SMARTDISH_P4_NATIVE_MODE:-}" ]] || { echo MVP_I3_SCOPE;exit 2; }
  [[ "$MVP_ACCEPT" == 1 || ( "$P3" == NO_GOAL && -z "${SMARTDISH_MVP_I3_LIVE_ROUTE:-}" ) || ( -z "$P3" && "$MVP_DIAG" == 1 && "${SMARTDISH_MVP_I3_LIVE_ROUTE:-}" == 1 && -z "${SMARTDISH_MVP_I3_LIVE_NO_GOAL:-}" ) ]] || { echo MVP_I3_SCOPE;exit 2; }
  PYTHONPATH="$WORK/scripts" /usr/bin/python3 -c 'import os;from smartdish_mvp_i3_live_route import admit_native as admit; print(admit(os.environ,os.environ["SMARTDISH_E_SOURCE_SHA"],os.environ["SMARTDISH_E_OWNER_PRODUCT_RUN"]))'
  mkdir "$ROOT/native_ingress"
  cmake -S scripts/p4_native_sensor_contact -B "$STATE/mvp_i3_native_ingress" -DCMAKE_BUILD_TYPE=Release > "$ROOT/native_ingress/build.log" 2>&1
  cmake --build "$STATE/mvp_i3_native_ingress" -j2 >> "$ROOT/native_ingress/build.log" 2>&1
  cp "$STATE/mvp_i3_native_ingress/p4_native_ingress" "$ROOT/native_ingress/p4_native_ingress"
  PYTHONPATH="$WORK/scripts" /usr/bin/python3 -c 'import os,sys;from smartdish_mvp_i3_live_route import admit_native as admit,require_binary; require_binary(sys.argv[1],admit(os.environ,os.environ["SMARTDISH_E_SOURCE_SHA"],os.environ["SMARTDISH_E_OWNER_PRODUCT_RUN"]))' "$ROOT/native_ingress/p4_native_ingress"
  sha256sum "$ROOT/native_ingress/p4_native_ingress" > "$ROOT/native_ingress/binary.sha256"
fi
if [[ -n "${SMARTDISH_P4_NATIVE_MODE:-}" ]]; then
  PYTHONPATH="$WORK/scripts" /usr/bin/python3 -c 'import os;from smartdish_qw_p4_native_owner import admit; print(admit(os.environ,os.environ["SMARTDISH_E_SOURCE_SHA"],os.environ["SMARTDISH_E_OWNER_PRODUCT_RUN"]))'
  if [[ "$SMARTDISH_P4_NATIVE_MODE" == B_NATIVE ]]; then
    mkdir "$ROOT/native_ingress"
    cmake -S scripts/p4_native_sensor_contact -B "$STATE/p4_native_ingress" -DCMAKE_BUILD_TYPE=Release > "$ROOT/native_ingress/build.log" 2>&1
    cmake --build "$STATE/p4_native_ingress" -j2 >> "$ROOT/native_ingress/build.log" 2>&1
    cp "$STATE/p4_native_ingress/p4_native_ingress" "$ROOT/native_ingress/p4_native_ingress"
    sha256sum "$ROOT/native_ingress/p4_native_ingress" > "$ROOT/native_ingress/binary.sha256"
  fi
fi
STARTED=1
/usr/bin/python3 -u scripts/smartdish_e_product_supervisor.py --owner \
  --phase "$ROOT/session/startup_phase.json" --report "$ROOT/supervisor.json" -- \
  /usr/bin/python3 -u scripts/smartdish_e_product_owner.py --pin "$PIN" --run-id "$RUN" "${MODEL_ARGS[@]}" \
  --out "$ROOT/session" --observer-plugin "$PLUGIN" --robot-source "$ROBOT" \
  --bridge-source src/restaurant_bringup/config/bridge.yaml --world-source src/restaurant_world/worlds/restaurant.sdf \
  --map maps/restaurant_map.yaml --poses src/smartdish_robot/config/table_poses.yaml --params "$PARAMS" 2>&1 | tee "$ROOT/console.log"
if [[ "${SMARTDISH_E_RTF80_OWNER_NATIVE_RECORDER:-0}" == 1 ]]; then
  # The supervisor has joined the complete product session and all owned
  # processes. No conversion or compression competes with moving control.
  /usr/bin/python3 scripts/smartdish_e_rtf04_owner_native.py --root "$ROOT" --repo "$WORK" --source-sha "$PIN" --run-id "$RUN" | tee "$ROOT/native_recorder/finalize.log"
fi
