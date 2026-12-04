#!/usr/bin/env bash
# One real, fresh simulation container. No apt, no fake evidence.
set -Eeuo pipefail
[[ "${GITHUB_ACTIONS:-}" == true && "${CI:-}" == true && -f /.dockerenv && "${SMARTDISH_E_COLD_SLOT:-}" =~ ^[123]$ && "${GITHUB_WORKSPACE:-}" == /work ]] || exit 2
EVD=generated/a04_live
test -s "$EVD/ci_runtime/image_id.txt"
cleanup() {
  rc=$?; trap - EXIT; set +e
  python3 scripts/smartdish_e_product_supervisor.py --cleanup-only --report "$EVD/archive_cleanup.json"
  cr=$?
  if [[ "$rc" == 0 && "$cr" != 0 ]]; then rc=$cr; fi
  exit "$rc"
}
trap cleanup EXIT
git config --global --add safe.directory /work
git config --global --add safe.directory /work/src/upstream/turtlebot3_simulations
test "$(git rev-parse HEAD)" = "$GITHUB_SHA"
test "$(git -C src/upstream/turtlebot3_simulations rev-parse HEAD)" = "$(cat "$EVD/upstream_sha.txt")"
set +u
source /opt/ros/jazzy/setup.bash
set -u
PYTHONPATH=scripts python3 -m pytest -q tests/test_smartdish_a04_launch_overlay.py tests/test_smartdish_a04_motion.py tests/test_smartdish_a04_ecm.py tests/test_smartdish_a04_shutdown.py | tee "$EVD/launch_overlay_l0.txt"
cmake -S scripts/smartdish_a04_observer -B /tmp/a04-observer 2>&1 | tee "$EVD/ecm_configure.log"
cmake --build /tmp/a04-observer -j2 2>&1 | tee "$EVD/ecm_build.log"
sha256sum /tmp/a04-observer/libsmartdish_a04_observer.so > "$EVD/ecm_binary.sha256"
dpkg-query -W ros-jazzy-gz-sim-vendor >> "$EVD/ecm_binary.sha256"
colcon build --packages-up-to restaurant_world restaurant_bringup smartdish_robot smartdish_ai smartdish_service
set +u
source install/setup.bash
set -u
ROBOT="$(ros2 pkg prefix turtlebot3_gazebo)/share/turtlebot3_gazebo/models/turtlebot3_waffle_pi/model.sdf"
PARAMS="$(ros2 pkg prefix nav2_bringup)/share/nav2_bringup/params/nav2_params.yaml"
entry=scripts/smartdish_e_ci_gazebo_stress.py
export SMARTDISH_E_STRESS_PROFILE="${SMARTDISH_E_STRESS_PROFILE:-baseline}"
case "$SMARTDISH_E_STRESS_PROFILE" in
  baseline|recover|block) ;;
  *) echo E_STRESS_PROFILE_INVALID >&2; exit 2 ;;
esac
MODE_ARGS=()
if [[ "${SMARTDISH_E_MVP_OFF_BASELINE:-0}" == 1 ]]; then
  [[ "${GITHUB_REF_NAME:-}" == feat/smartdish-mvp-runtime-lightweight && "${SMARTDISH_E_MVP_PROFILE:-}" == MVP_LIGHT && "${SMARTDISH_E_STRESS_PROFILE:-}" == baseline && "${ROS_DOMAIN_ID:-}" == 198 ]] || exit 2
  # The wrapper has already verified the cold slot and pinned image. Existing
  # OFF runtime deliberately rejects COLD_SLOT; never mix OFF and predictor double.
  unset SMARTDISH_E_COLD_SLOT
  export SMARTDISH_E_CI_PRODUCT_OFF=1
  PYTHONPATH=scripts python3 -c 'import os; from smartdish_e_product_mode import off_ci; off_ci(os.environ,container=True)'
  MODE_ARGS=(--ai-off)
fi
xvfb-run -a -s '-screen 0 1280x720x24' python3 -u scripts/smartdish_e_product_supervisor.py --phase "$EVD/session/startup_phase.json" --report "$EVD/supervisor.json" -- python3 -u "$entry" "${MODE_ARGS[@]}" --observer-plugin /tmp/a04-observer/libsmartdish_a04_observer.so --out "$EVD/session" --robot-source "$ROBOT" --bridge-source src/restaurant_bringup/config/bridge.yaml --world-source src/restaurant_world/worlds/restaurant.sdf --map maps/restaurant_map.yaml --poses src/smartdish_robot/config/table_poses.yaml --params "$PARAMS"
