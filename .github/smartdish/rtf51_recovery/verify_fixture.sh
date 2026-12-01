#!/bin/bash
set -Eeuo pipefail
# Only CI isolated fixture; never modify Owner environment.
apt-get update -qq
apt-get install -y -qq ros-jazzy-ros-gz-interfaces libssl-dev build-essential cmake
set +u
source /opt/ros/jazzy/setup.bash
set -u
cmake -S /src/tests/rtf80_native_spool -B /tmp/build -DCMAKE_BUILD_TYPE=Release
cmake --build /tmp/build -j2
chmod -R a+rX /tmp/build
dir=$(mktemp -d /tmp/rtf51-ros.XXXXXXXX)
# Root-owned wrapper makes only isolated synthetic failure evidence readable by CI.
# Keep original exit status; no permission changes to product or Owner files.
cleanup() {
  status=$?
  trap - EXIT
  if [ -d /diagnostics/fixture ]; then
    chmod -R a+rX /diagnostics/fixture || status=1
  fi
  rm -rf -- "$dir"
  exit "$status"
}
trap cleanup EXIT
chown nobody:nogroup "$dir"
chmod 700 "$dir"
export HOME="$dir" ROS_LOG_DIR="$dir/log"
# CI mount only. Preserve receipts/spool even on fixture failure.
if [ -d /diagnostics ]; then
  mkdir /diagnostics/fixture
  chown nobody:nogroup /diagnostics/fixture
  chmod 700 /diagnostics/fixture
  export RTF51_PROOF_DIR=/diagnostics/fixture
fi
su -m -s /bin/bash nobody -c 'set -e; test "$(id -u)" != 0; test -w "$HOME"; mkdir -m 700 "$ROS_LOG_DIR"; test -w "$ROS_LOG_DIR"; source /opt/ros/jazzy/setup.bash; ROS_DOMAIN_ID=227 ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST /usr/bin/python3 /src/tests/smartdish_e_rtf80_manifest_dds.py /tmp/build/rtf80_native_spool'
