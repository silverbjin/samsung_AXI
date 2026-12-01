$ErrorActionPreference='Stop'
if ($env:COMPUTERNAME -ne 'DESKTOP-EDHHFAG') {throw 'WRONG_HOST'}
$linux=@'
set -Eeuo pipefail
umask 077
set +u
source /opt/ros/jazzy/setup.bash
set -u
pin=865fc2e35e37aabc034be27ca6eabb988fc8c161
base=efd51460dd3f35185f2e0df2c5915b1bd268c60d
repo="$HOME/samsung_AXI_e_product_recovery/$base"
test "$(git -C "$repo" rev-parse HEAD)" = "$base"
tmp="$(mktemp -d)";trap 'rm -rf -- "$tmp"' EXIT
# Separate temporary repository avoids mutating the original checkout.
git -C "$tmp" init -q
git -C "$tmp" fetch --no-tags --depth=1 https://github.com/silverbjin/samsung_AXI.git "$pin"
test "$(git -C "$tmp" rev-parse FETCH_HEAD)" = "$pin"
git -C "$tmp" archive "$pin" scripts tests/perf_native_projection tests/smartdish_e_perf_native_projection_dds.py src/smartdish_robot | tar -xf - -C "$tmp"
cmake -S "$tmp/tests/perf_native_projection" -B "$tmp/build" -DCMAKE_BUILD_TYPE=Release > "$tmp/build.log" 2>&1 || { tail -80 "$tmp/build.log";exit 2; }
cmake --build "$tmp/build" -j2 >> "$tmp/build.log" 2>&1 || { tail -80 "$tmp/build.log";exit 2; }
archive="$HOME/.local/state/smartdish-e-product/$base/runs/20261201T094853Z-4956/a04-live.tar.gz"
test -f "$archive"
out="$HOME/SmartDish_Diagnostics/RTF02_NATIVE_DDS_20261201T094853Z-4956.json"
export PYTHONPATH="$tmp/src/smartdish_robot:${PYTHONPATH:-}"
export ROS_DOMAIN_ID=225 ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST
/usr/bin/python3 "$tmp/tests/smartdish_e_perf_native_projection_dds.py" "$archive" 1291dd7987d3d13c070c8f0865e7effd76803f4540b8a8234288776d44fc1f8b "$base" 20261201T094853Z-4956 "$tmp/build/libsmartdish_perf_projection.so" "$out"
sha256sum "$out"

'@
$encoded=[Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($linux.Replace("`r`n","`n")))
& "$env:SystemRoot\System32\wsl.exe" -d Ubuntu-24.04 --exec /bin/bash --noprofile --norc -c "printf '%s' $encoded | /usr/bin/base64 -d | /bin/bash --noprofile --norc"
exit $LASTEXITCODE
