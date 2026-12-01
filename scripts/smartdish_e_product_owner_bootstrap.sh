#!/usr/bin/env bash
# Fresh WSL2 provisioning wrapper. Exact reviewed Owner/C pins; never train/download private weights.
set -Eeuo pipefail
umask 077
MODE="${1:---run}"
[[ $# -le 1 && "$MODE" =~ ^--(prepare|preflight|run|integration-test|off-test)$ ]] || { echo E_BOOTSTRAP_BAD_MODE; exit 2; }
BOOT_PIN="${SMARTDISH_E_BOOTSTRAP_SHA:-}"
# A release command must explicitly authorize the exact private execution PIN.
# Never silently dispatch a historical runner from a newer bootstrap.
OWNER_PIN="$BOOT_PIN"
C_PIN=ea0de9ce0c5b9ee1c500421b9de0feea5f68cffc
RUNTIME_PIN="$BOOT_PIN"
RAW=https://raw.githubusercontent.com/silverbjin/samsung_AXI
[[ "$BOOT_PIN" =~ ^[0-9a-f]{40}$ ]] || { echo E_BOOTSTRAP_IMMUTABLE_PIN_REQUIRED;exit 2; }
if [[ "$MODE" != --prepare ]]; then
  [[ "${SMARTDISH_E_OWNER_RELEASE_SHA:-}" == "$BOOT_PIN" ]] || { echo E_BOOTSTRAP_EXPLICIT_OWNER_RELEASE_PIN_REQUIRED;exit 2; }
fi
[[ "$EUID" != 0 && -n "${WSL_DISTRO_NAME:-}" && -z "${GITHUB_ACTIONS:-}" && "${CI:-}" != true && -t 0 ]] || { echo E_BOOTSTRAP_WSL2_USER_TTY_REQUIRED;exit 2; }
grep -qi microsoft /proc/sys/kernel/osrelease || { echo E_BOOTSTRAP_WSL_KERNEL_REQUIRED;exit 2; }
. /etc/os-release
[[ "$ID" == ubuntu && "$VERSION_ID" == 24.04 && "$(uname -m)" == x86_64 ]] || { echo E_BOOTSTRAP_UBUNTU_2404_AMD64_REQUIRED;exit 2; }
[[ -x /usr/bin/python3 ]] && /usr/bin/python3 -c 'import sys;assert sys.version_info[:2]==(3,12)' || { echo E_BOOTSTRAP_PYTHON312_REQUIRED;exit 2; }
[[ -z "${VIRTUAL_ENV:-}" && -z "${CONDA_PREFIX:-}" ]] || { echo E_BOOTSTRAP_DEACTIVATE_OTHER_VENV;exit 2; }
[[ -n "${DISPLAY:-}" ]] || { echo E_BOOTSTRAP_WSLG_DISPLAY_REQUIRED;exit 2; }
command -v curl >/dev/null || { echo E_BOOTSTRAP_INSTALL_CURL_FIRST;exit 2; }
CHECKPOINT="${SMARTDISH_C_V1_CHECKPOINT:-$HOME/smartdish_c_v1_p2_private/c_v1_frozen_head.pt}"
MODEL_SOURCE="${SMARTDISH_C_V1_MODEL_SOURCE:-}"
if [[ "$MODE" != --off-test ]]; then
[[ "$CHECKPOINT" = /* ]] || { echo E_BOOTSTRAP_CHECKPOINT_ABSOLUTE_PATH_REQUIRED;exit 2; }
case "$(realpath -m "$CHECKPOINT")" in /mnt/*|"$(realpath -m "$HOME/samsung_AXI_e_product_recovery")"/*) echo E_BOOTSTRAP_MODEL_DEST_MUST_BE_PRIVATE_EXT4_OUTSIDE_REPO;exit 2;; esac
fi
RUN="$(date -u +%Y%m%dT%H%M%SZ)-$$"
if [[ ( "$MODE" == --integration-test || "$MODE" == --run || "$MODE" == --off-test ) && -n "${SMARTDISH_E_DIAGNOSTIC_RUN_ID:-}" ]]; then
  [[ "$SMARTDISH_E_DIAGNOSTIC_RUN_ID" =~ ^[0-9]{8}T[0-9]{6}Z-[0-9]+$ ]] || { echo E_BOOTSTRAP_BAD_DIAGNOSTIC_RUN_ID;exit 2; }
  RUN="$SMARTDISH_E_DIAGNOSTIC_RUN_ID"
fi
OUT="$HOME/.local/state/smartdish-e-bootstrap/$RUN"
mkdir -p "$(dirname "$OUT")";mkdir "$OUT"
TMP="$(mktemp -d)"
stage=DOWNLOAD
finish() {
  rc=$?
  trap - EXIT INT TERM
  printf 'bootstrap_pin=%s\nowner_pin=%s\nc_installer_pin=%s\nmode=%s\nstage=%s\nexit_code=%s\nrun_id=%s\nhost=%s\n' "$BOOT_PIN" "$RUNTIME_PIN" "$C_PIN" "$MODE" "$stage" "$rc" "$RUN" "$(hostname)" > "$OUT/status.txt"
  rm -rf -- "$TMP"
  if (cd "$OUT" && find . -type f ! -name SHA256SUMS -print0 | sort -z | xargs -0 -r sha256sum > SHA256SUMS) &&
     tar -C "$OUT" -czf "$OUT.tar.gz.tmp" . && mv "$OUT.tar.gz.tmp" "$OUT.tar.gz" &&
     sha256sum "$OUT.tar.gz" > "$OUT.tar.gz.sha256.tmp" && mv "$OUT.tar.gz.sha256.tmp" "$OUT.tar.gz.sha256"; then
    echo "E_BOOTSTRAP_EVIDENCE=$OUT.tar.gz"
    cat "$OUT.tar.gz.sha256"
  else echo E_BOOTSTRAP_EVIDENCE_FAILED; exit 2; fi
  exit "$rc"
}
trap finish EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
fetch() { curl --fail --silent --show-error --location --retry 2 --connect-timeout 15 --max-time 120 "$RAW/$1/scripts/$2" -o "$TMP/$2"; }
fetch "$BOOT_PIN" smartdish_e_product_owner_bootstrap.sh
cmp -s "$(realpath "${BASH_SOURCE[0]}")" "$TMP/smartdish_e_product_owner_bootstrap.sh" || { echo E_BOOTSTRAP_SELF_PIN_MISMATCH;exit 2; }
if [[ "$MODE" != --off-test ]]; then fetch "$BOOT_PIN" smartdish_e_product_owner_model_import.py; fi
stage=MODEL
model_ready=0
if [[ "$MODE" == --off-test ]]; then
  echo E_BOOTSTRAP_OFF_NO_MODEL_REQUIRED | tee "$OUT/model.log"
  model_ready=1
elif [[ "$MODE" == --integration-test ]]; then
  echo E_BOOTSTRAP_SYNTHETIC_MODE_PRIVATE_MODEL_NOT_REQUIRED | tee "$OUT/model.log"
  model_ready=1
else
if [[ ! -e "$CHECKPOINT" && ! -L "$CHECKPOINT" && -z "$MODEL_SOURCE" && "$MODE" != --prepare ]]; then
  echo '기존 PC에서 승인된 c_v1_frozen_head.pt 원본을 USB 또는 Windows 로컬 디스크로 이전하십시오.'
  echo '원본의 절대 경로(/mnt/c/... 또는 /mnt/d/...)를 입력하십시오. 빈 입력은 종료합니다.'
  printf '%s\n' 'Private checkpoint source: 절대 경로를 입력하고 Enter를 누르십시오.'
  read -r MODEL_SOURCE </dev/tty
fi
MODEL_ARGS=(--dest "$CHECKPOINT")
if [[ -n "$MODEL_SOURCE" ]]; then MODEL_ARGS+=(--source "$MODEL_SOURCE"); fi
model_ready=0
if /usr/bin/python3 "$TMP/smartdish_e_product_owner_model_import.py" "${MODEL_ARGS[@]}" | tee "$OUT/model.log"; then model_ready=1; fi
if [[ "$model_ready" == 0 && "$MODE" != --prepare ]]; then
  echo E_BOOTSTRAP_MODEL_TRANSFER_REQUIRED
  exit 2
fi
fi
stage=SYSTEM_DEPS
# CI's reviewed dependencies, plus local replay/GUI/venv tooling.
packages=(ca-certificates curl git cmake g++ make util-linux python3.12-venv python3-colcon-common-extensions
  python3-pytest python3-yaml python3-pil python3-numpy python3-scipy python3-pandas python3-matplotlib python3-tk
  mesa-utils ros-jazzy-ros-base ros-jazzy-gz-sim-vendor ros-jazzy-gz-plugin-vendor ros-jazzy-gz-transport-vendor ros-jazzy-gz-msgs-vendor ros-jazzy-ros-gz
  ros-jazzy-nav2-bringup ros-jazzy-navigation2 ros-jazzy-robot-state-publisher ros-jazzy-tf2-ros)
missing=()
for pkg in "${packages[@]}"; do
  if [[ "$(dpkg-query -W -f='${Status}' "$pkg" 2>/dev/null || true)" != "install ok installed" ]]; then missing+=("$pkg"); fi
done
VENV="$HOME/.venvs/smartdish-c-v1-py312-cpu"
# Classify platform presence separately from model and subsequent ABI validity.
if [[ ! -e /opt/ros/jazzy/setup.bash && ! -e "$VENV" && ! -L "$VENV" ]]; then
  INITIAL_CLASS=FRESH
elif (( ${#missing[@]} )) || [[ ! -f /opt/ros/jazzy/setup.bash || ! -d "$VENV" ]]; then
  INITIAL_CLASS=PARTIAL
else INITIAL_CLASS=EXISTING_UNVERIFIED; fi
echo "E_BOOTSTRAP_ENV_INITIAL=$INITIAL_CLASS" | tee "$OUT/environment.log"
if (( ${#missing[@]} )); then
  printf 'E_BOOTSTRAP_MISSING_APT=%s\n' "${missing[@]}" | tee "$OUT/missing_apt.log"
  printf '%s\n' '누락 시스템 패키지 설치 승인: YES-E-INSTALL-DEPS 를 입력하고 Enter를 누르십시오.'
  read -r consent </dev/tty
  [[ "$consent" == YES-E-INSTALL-DEPS ]] || { echo E_BOOTSTRAP_SYSTEM_INSTALL_DECLINED;exit 2; }
  sudo apt-get update 2>&1 | tee "$OUT/apt_update.log"
  if ! apt-cache show ros-jazzy-ros-base >/dev/null 2>&1; then
    # Do not overwrite or silently change existing ROS repository configuration.
    if dpkg-query -W -f='${Status}' ros2-apt-source 2>/dev/null | grep -qx 'install ok installed' ||
       grep -Rsq 'packages.ros.org/ros2/ubuntu' /etc/apt/sources.list /etc/apt/sources.list.d 2>/dev/null; then
      echo E_BOOTSTRAP_EXISTING_ROS_APT_SOURCE_NEEDS_REVIEW;exit 2
    fi
    # Reviewed official ros-apt-source release asset, fixed SHA from GitHub release metadata.
    curl -fsSL --retry 2 --connect-timeout 15 --max-time 120 -o "$TMP/ros2-apt-source_1.3.0.noble_all.deb" \
      https://github.com/ros-infrastructure/ros-apt-source/releases/download/1.3.0/ros2-apt-source_1.3.0.noble_all.deb
    printf '%s  %s\n' f31d84adf5054c7d60ded0e82c0f776a77ea33af53d08f40b9ad7c94cca55296 "$TMP/ros2-apt-source_1.3.0.noble_all.deb" | sha256sum -c -
    sudo apt-get install -y "$TMP/ros2-apt-source_1.3.0.noble_all.deb" 2>&1 | tee "$OUT/ros_apt_source.log"
    sudo apt-get update 2>&1 | tee "$OUT/apt_ros_update.log"
  fi
  # All requested packages must resolve before proceeding. No dist-upgrade, no system pip.
  for pkg in "${missing[@]}"; do
    apt-cache show "$pkg" >/dev/null 2>&1 || { echo "E_BOOTSTRAP_APT_PACKAGE_UNAVAILABLE=$pkg"; echo 'Ubuntu noble universe/noble-updates 및 ROS 공식 저장소 설정을 확인하십시오.';exit 2; }
  done
  sudo apt-get install -y --no-install-recommends "${missing[@]}" 2>&1 | tee "$OUT/apt_install.log"
else echo E_BOOTSTRAP_SYSTEM_DEPS_REUSED; fi
[[ -f /opt/ros/jazzy/setup.bash ]] || { echo E_BOOTSTRAP_JAZZY_MISSING;exit 2; }
unset AMENT_PREFIX_PATH COLCON_PREFIX_PATH CMAKE_PREFIX_PATH PYTHONPATH LD_LIBRARY_PATH PYTHONHOME PYTHONUSERBASE PYTHONOPTIMIZE
export PYTHONNOUSERSITE=1
set +u
source /opt/ros/jazzy/setup.bash
set -u
/usr/bin/python3 -c 'import numpy,scipy,pandas,matplotlib,PIL,yaml,tkinter,rclpy' || { echo E_BOOTSTRAP_SYSTEM_PYTHON_ABI_FAILED;exit 2; }
dpkg-query -W -f='${Package} ${Version}\n' "${packages[@]}" > "$OUT/system_versions.txt"
stage=RENDERER
# GPU default: no silent software fallback or permanent shell edits.
glxinfo -B > "$OUT/renderer.log" 2>&1 || { echo E_BOOTSTRAP_WSLG_GLX_FAILED;exit 2; }
if grep -Eiq 'OpenGL renderer string:.*(llvmpipe|softpipe|swrast|software rasterizer|Microsoft Basic Render)' "$OUT/renderer.log" || [[ "${LIBGL_ALWAYS_SOFTWARE:-}" == 1 ]]; then
  echo E_BOOTSTRAP_SOFTWARE_RENDERER_BLOCKED
  echo 'WSLg/Windows GPU 드라이버와 기존 GALLIUM_DRIVER=d3d12 설정을 확인하십시오.'
  exit 2
fi
grep -q 'OpenGL renderer string:' "$OUT/renderer.log" || { echo E_BOOTSTRAP_RENDERER_UNPROVEN;exit 2; }
if [[ -n "${SMARTDISH_E_EXPECT_GPU:-}" ]]; then
  [[ "$SMARTDISH_E_EXPECT_GPU" =~ ^(NVIDIA|Intel|AMD)$ ]] || { echo E_BOOTSTRAP_BAD_EXPECT_GPU;exit 2; }
  grep -Ei 'OpenGL renderer string:' "$OUT/renderer.log" | grep -Fi "$SMARTDISH_E_EXPECT_GPU" >/dev/null || { echo E_BOOTSTRAP_GPU_SELECTION_MISMATCH;exit 2; }
  grep -Eq 'Accelerated:[[:space:]]+yes' "$OUT/renderer.log" || { echo E_BOOTSTRAP_GPU_ACCELERATION_UNPROVEN;exit 2; }
fi
{ hostname; printf 'expected_gpu=%s\n' "${SMARTDISH_E_EXPECT_GPU:-AUTO}"; printenv | grep -E '^(GALLIUM_DRIVER|MESA_D3D12_DEFAULT_ADAPTER_NAME|LIBGL_ALWAYS_SOFTWARE)=' || true; } > "$OUT/gpu_selection.txt"
stage=C_RUNTIME
fetch "$BOOT_PIN" smartdish_e_product_owner_once.sh
if [[ "$MODE" == --off-test ]]; then
  echo E_BOOTSTRAP_OFF_SKIP_C_RUNTIME
else
fetch "$OWNER_PIN" smartdish_e_c_runtime_guard.py
fetch "$C_PIN" smartdish_c_v1_install_cpu_venv.sh
check_blob() { [[ "$(git hash-object --no-filters "$TMP/$1")" == "$2" ]] || { echo "E_BOOTSTRAP_FILE_BLOB_DRIFT=$1";exit 2; }; }
check_blob smartdish_e_c_runtime_guard.py f0e08373d887c03c7f7cd3692f39cc26e1bdd92b
check_blob smartdish_c_v1_install_cpu_venv.sh 39f800d5bbe8844d7d4710767433517987e79ee6
# Owner runner independently compares its bytes with the exact detached checkout before building.
VENV="$HOME/.venvs/smartdish-c-v1-py312-cpu"
if [[ -e "$VENV" || -L "$VENV" ]]; then
  # Existing incomplete or foreign venv is never repaired/replaced implicitly.
  /usr/bin/python3 "$TMP/smartdish_e_c_runtime_guard.py" --c-venv "$VENV" --ros-python /usr/bin/python3 | tee "$OUT/c_guard.log" ||
    { echo E_BOOTSTRAP_ENV_CLASS=DRIFT | tee -a "$OUT/environment.log"; echo E_BOOTSTRAP_EXISTING_C_VENV_REVIEW_REQUIRED;exit 2; }
else
  echo E_BOOTSTRAP_INSTALL_C_CPU_VENV
  SMARTDISH_C_PIN="$C_PIN" bash "$TMP/smartdish_c_v1_install_cpu_venv.sh" | tee "$OUT/c_install.log"
  /usr/bin/python3 "$TMP/smartdish_e_c_runtime_guard.py" --c-venv "$VENV" --ros-python /usr/bin/python3 | tee "$OUT/c_guard.log"
fi
fi
stage=READY
echo E_BOOTSTRAP_ENV_CLASS=READY | tee -a "$OUT/environment.log"
if [[ "$model_ready" == 0 ]]; then echo E_BOOTSTRAP_RUNTIME_READY_PRIVATE_MODEL_MISSING;exit 2; fi
# Recheck destination after provisioning; no download or regeneration of private weights.
if [[ "$MODE" != --integration-test && "$MODE" != --off-test ]]; then
  /usr/bin/python3 "$TMP/smartdish_e_product_owner_model_import.py" --dest "$CHECKPOINT" | tee "$OUT/model_final.log"
fi
echo E_BOOTSTRAP_ENVIRONMENT_READY
if [[ "$MODE" == --prepare ]]; then exit 0; fi
stage=OWNER
if [[ "$MODE" == --integration-test || "$MODE" == --off-test ]]; then
  SMARTDISH_E_SOURCE_SHA="$BOOT_PIN" bash "$TMP/smartdish_e_product_owner_once.sh" "$MODE"
else
  SMARTDISH_E_SOURCE_SHA="$OWNER_PIN" SMARTDISH_C_V1_CHECKPOINT="$CHECKPOINT" bash "$TMP/smartdish_e_product_owner_once.sh" "$MODE"
fi
stage=COMPLETE
