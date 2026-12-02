#!/usr/bin/env bash
# One targeted real Gazebo + isolated actual synthetic C process. No private model.
set -Eeuo pipefail
[[ "${GITHUB_ACTIONS:-}" == true && "${CI:-}" == true && -f /.dockerenv && -z "${WSL_DISTRO_NAME:-}" ]] || exit 2
MODE=ON
if [[ "${SMARTDISH_E_CI_PRODUCT_OFF:-}" == 1 ]]; then
  PYTHONPATH=scripts /usr/bin/python3 -c 'import os; from smartdish_e_product_mode import off_ci; off_ci(os.environ,container=True)'
  MODE=OFF
else
  [[ "${SMARTDISH_E_CI_SYNTHETIC_L2:-}" == 1 ]] || exit 2
fi
EVD=generated/a04_live
mkdir -p "$EVD"
git config --global --add safe.directory "$GITHUB_WORKSPACE"
test "$(git rev-parse HEAD)" = "$GITHUB_SHA"
printf '%s\n' "$GITHUB_SHA" > "$EVD/source_sha.txt"
UP_PIN=45633014a14e8f438495b532a723e4ad45cbbd31
UP=src/upstream/turtlebot3_simulations
mkdir -p "$UP"
git init -q "$UP"
git -C "$UP" remote add origin https://github.com/ROBOTIS-GIT/turtlebot3_simulations.git
git -C "$UP" fetch -q --depth 1 origin "$UP_PIN"
git -C "$UP" checkout -q --detach FETCH_HEAD
test "$(git -C "$UP" rev-parse HEAD)" = "$UP_PIN"
printf '%s\n' "$UP_PIN" > "$EVD/upstream_sha.txt"
# The signed mirror helper intentionally changes the disposable container's
# Ubuntu source URLs. Invoke it exactly once; include optional deps up front.
apt_extra=()
if [[ "${SMARTDISH_E_RTF04_CI_NATIVE_RECORDER:-0}" == 1 ]]; then
  [[ "$MODE" == OFF ]] || exit 2
  apt_extra+=(libssl-dev)
fi
SMARTDISH_CI_APT_LOG_DIR="$EVD/apt" bash scripts/smartdish_e_ci_apt.sh git cmake g++ make ros-jazzy-gz-sim-vendor ros-jazzy-gz-plugin-vendor ros-jazzy-gz-transport-vendor ros-jazzy-gz-msgs-vendor python3-colcon-common-extensions python3-pytest python3-yaml python3-pil python3-numpy python3-scipy xvfb xauth mesa-utils ros-jazzy-ros-gz ros-jazzy-nav2-bringup ros-jazzy-navigation2 ros-jazzy-robot-state-publisher ros-jazzy-tf2-ros python3-tk python3.12-venv "${apt_extra[@]}"
dpkg-query -W -f='${binary:Package}\t${Version}\n' | LC_ALL=C sort > "$EVD/ci_fixture_packages.tsv"
set +u
source /opt/ros/jazzy/setup.bash
set -u
cmake -S scripts/smartdish_a04_observer -B /tmp/a04-observer 2>&1 | tee "$EVD/ecm_configure.log"
cmake --build /tmp/a04-observer -j2 2>&1 | tee "$EVD/ecm_build.log"
sha256sum /tmp/a04-observer/libsmartdish_a04_observer.so > "$EVD/ecm_binary.sha256"
if [[ "${SMARTDISH_E_ARCH_CONTACT_NATIVE:-0}" == 1 ]]; then
  mkdir -p "$EVD/contact_projection"
  cmake -S tests/perf_native_projection -B /tmp/a04-contact-projection -DCMAKE_BUILD_TYPE=Release -DCMAKE_LIBRARY_OUTPUT_DIRECTORY="$PWD/$EVD/contact_projection" 2>&1 | tee "$EVD/contact_projection/configure.log"
  cmake --build /tmp/a04-contact-projection --parallel 2 2>&1 | tee "$EVD/contact_projection/build.log"
  /usr/bin/python3 scripts/smartdish_e_arch_contact_admission.py --root "$EVD" --repo "$GITHUB_WORKSPACE" --source-sha "$GITHUB_SHA" --run-id "$GITHUB_RUN_ID"
fi
if [[ "${SMARTDISH_E_RTF04_CI_NATIVE_RECORDER:-0}" == 1 ]]; then
  mkdir "$EVD/native_recorder"
  cmake -S tests/rtf80_native_spool -B /tmp/rtf04-native -DCMAKE_BUILD_TYPE=Release > "$EVD/native_recorder/build.log" 2>&1
  cmake --build /tmp/rtf04-native --target rtf04_native_protocol -j2 >> "$EVD/native_recorder/build.log" 2>&1
  cp /tmp/rtf04-native/rtf04_native_protocol "$EVD/native_recorder/rtf04_native_protocol"
fi
colcon build --packages-up-to restaurant_world restaurant_bringup smartdish_robot smartdish_ai smartdish_service 2>&1 | tee "$EVD/build.log"
set +u
source install/setup.bash
set -u
/usr/bin/python3 scripts/smartdish_e_product_owner_installed.py --root "$GITHUB_WORKSPACE" --pin "$GITHUB_SHA" --install-base "$GITHUB_WORKSPACE/install" --out "$EVD/installed_origin.json"
MODE_ARGS=(--ai-off)
if [[ "$MODE" == ON ]]; then
/usr/bin/python3 -m venv /tmp/e-ci-torch
/tmp/e-ci-torch/bin/python -m pip install --disable-pip-version-check --index-url https://download.pytorch.org/whl/cpu torch==2.5.1+cpu torchvision==0.20.1+cpu 2>&1 | tee "$EVD/torch_install.log"
/tmp/e-ci-torch/bin/python -m pip install --disable-pip-version-check numpy==1.26.4 Pillow==10.2.0 2>&1 | tee "$EVD/pin_install.log"
/tmp/e-ci-torch/bin/python -m pip freeze > "$EVD/ci_fixture_pip.txt"
/tmp/e-ci-torch/bin/python scripts/smartdish_e_product_fixture_model.py --out /tmp/e-ci-fixture.pt --report "$EVD/model_preflight.json"
export SMARTDISH_E_C_SITE_PACKAGES=/tmp/e-ci-torch/lib/python3.12/site-packages
export SMARTDISH_E_FIXTURE_SHA="$(sha256sum /tmp/e-ci-fixture.pt | cut -d' ' -f1)"
PYTHONPATH=scripts /usr/bin/python3 - <<'PY'
import hashlib,json,os
from pathlib import Path
from smartdish_e_product_owner_scope import CI_FIXTURE_SCOPE
p=Path("generated/a04_live");m=p/"model_preflight.json";d=json.loads(m.read_text());d["fixture_format_scope"]=d["scope"];d["scope"]=CI_FIXTURE_SCOPE
m.write_text(json.dumps(d,indent=2)+"\n")
h=lambda f:hashlib.sha256((p/f).read_bytes()).hexdigest()
(p/"ci_fixture_runtime.json").write_text(json.dumps(dict(source_sha=os.environ["GITHUB_SHA"],run_id=os.environ["GITHUB_RUN_ID"],base_ref="ros:jazzy-ros-base-noble@sha256:5147d3ae250ce754afd399f6bfec15b33dd4e473ca357e30432a3182031bfad6",packages_sha256=h("ci_fixture_packages.tsv"),pip_sha256=h("ci_fixture_pip.txt")),indent=2)+"\n")
PY
MODE_ARGS=(--ci-fixture-checkpoint /tmp/e-ci-fixture.pt)
fi
ROBOT="$(ros2 pkg prefix turtlebot3_gazebo)/share/turtlebot3_gazebo/models/turtlebot3_waffle_pi/model.sdf"
PARAMS="$(ros2 pkg prefix nav2_bringup)/share/nav2_bringup/params/nav2_params.yaml"
export RESTAURANT_ROOT="$GITHUB_WORKSPACE"
# Source/installed/runtime inputs shared by both modes; no generated checkpoint in OFF.
MODE="$MODE" ROBOT="$ROBOT" PARAMS="$PARAMS" PYTHONPATH=scripts /usr/bin/python3 - <<'PY'
import os,json,hashlib
from pathlib import Path
p=Path("generated/a04_live"); h=lambda f:hashlib.sha256(Path(f).read_bytes()).hexdigest()
inputs={k:h(v) for k,v in {"robot_source":os.environ["ROBOT"],"nav2_source":os.environ["PARAMS"],"bridge_source":"src/restaurant_bringup/config/bridge.yaml","world_source":"src/restaurant_world/worlds/restaurant.sdf","map_yaml":"maps/restaurant_map.yaml","poses":"src/smartdish_robot/config/table_poses.yaml","observer_binary":"/tmp/a04-observer/libsmartdish_a04_observer.so"}.items()}
origin=json.loads((p/"installed_origin.json").read_text())
mods={r["package"]+"."+r["module"]:r["sha256"] for r in origin["records"] if "module" in r and r["package"] in ("smartdish_robot","smartdish_service")}
(p/"common_input_manifest.json").write_text(json.dumps(dict(source_sha=os.environ["GITHUB_SHA"],run_id=os.environ["GITHUB_RUN_ID"],mode=os.environ["MODE"],inputs=inputs,installed_common_modules=mods,packages_sha256=h(p/"ci_fixture_packages.tsv"),base_ref="ros:jazzy-ros-base-noble@sha256:5147d3ae250ce754afd399f6bfec15b33dd4e473ca357e30432a3182031bfad6"),indent=2,sort_keys=True)+"\n")
PY
cleanup() {
  rc=$?;trap - EXIT;set +e
  /usr/bin/python3 scripts/smartdish_e_product_supervisor.py --cleanup-only --report "$EVD/archive_cleanup.json"
  cr=$?;if [[ "$rc" == 0 && "$cr" != 0 ]]; then rc=$cr;fi
  exit "$rc"
}
trap cleanup EXIT
xvfb-run -a -s '-screen 0 1280x720x24' /usr/bin/python3 -u scripts/smartdish_e_product_supervisor.py --phase "$EVD/session/startup_phase.json" --report "$EVD/supervisor.json" -- /usr/bin/python3 -u scripts/smartdish_e_product_session.py "${MODE_ARGS[@]}" --observer-plugin /tmp/a04-observer/libsmartdish_a04_observer.so --out "$EVD/session" --robot-source "$ROBOT" --bridge-source src/restaurant_bringup/config/bridge.yaml --world-source src/restaurant_world/worlds/restaurant.sdf --map maps/restaurant_map.yaml --poses src/smartdish_robot/config/table_poses.yaml --params "$PARAMS"
if [[ "${SMARTDISH_E_RTF04_CI_NATIVE_RECORDER:-0}" == 1 ]]; then
  /usr/bin/python3 scripts/smartdish_e_rtf04_owner_native.py --ci-off --root "$EVD" --repo "$GITHUB_WORKSPACE" --source-sha "$GITHUB_SHA" --run-id "$GITHUB_RUN_ID" | tee "$EVD/native_recorder/finalize.log"
fi
