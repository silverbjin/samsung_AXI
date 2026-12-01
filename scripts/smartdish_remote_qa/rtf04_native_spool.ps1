$ErrorActionPreference='Stop'
if ($env:COMPUTERNAME -ne 'DESKTOP-EDHHFAG') {throw 'WRONG_HOST'}
$linux=@'
set -Eeuo pipefail
umask 077
set +u
source /opt/ros/jazzy/setup.bash
set -u
pin=d3475f36df8bd678c70b0db10054ecf88b0acd4f
base=efd51460dd3f35185f2e0df2c5915b1bd268c60d
repo="$HOME/samsung_AXI_e_product_recovery/$base"
test "$(git -C "$repo" rev-parse HEAD)" = "$base"
tmp="$(mktemp -d)";trap 'rm -rf -- "$tmp"' EXIT
# Separate temporary repository avoids mutating the original checkout.
git -C "$tmp" init -q
git -C "$tmp" fetch --no-tags --depth=1 https://github.com/silverbjin/samsung_AXI.git "$pin"
test "$(git -C "$tmp" rev-parse FETCH_HEAD)" = "$pin"
git -C "$tmp" archive "$pin" scripts tests/rtf80_native_spool tests/smartdish_e_rtf80_spool_dds.py src/smartdish_robot | tar -xf - -C "$tmp"
cmake -S "$tmp/tests/rtf80_native_spool" -B "$tmp/build" -DCMAKE_BUILD_TYPE=Release > "$tmp/build.log" 2>&1 || { tail -80 "$tmp/build.log";exit 2; }
cmake --build "$tmp/build" -j2 >> "$tmp/build.log" 2>&1 || { tail -80 "$tmp/build.log";exit 2; }
archive="$HOME/.local/state/smartdish-e-product/$base/runs/20261201T094853Z-4956/a04-live.tar.gz"
test -f "$archive"
out="$HOME/SmartDish_Diagnostics/RTF04_NATIVE_SPOOL_DDS_20261201T094853Z-4956.json"
export PYTHONPATH="$tmp/src/smartdish_robot:${PYTHONPATH:-}"
export ROS_DOMAIN_ID=227 ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST
/usr/bin/python3 "$tmp/tests/smartdish_e_rtf80_spool_dds.py" --archive "$archive" --archive-sha 1291dd7987d3d13c070c8f0865e7effd76803f4540b8a8234288776d44fc1f8b --source-sha "$base" --run-id 20261201T094853Z-4956 --native "$tmp/build/rtf80_native_spool" --out "$out"
/usr/bin/python3 "$tmp/scripts/smartdish_e_rtf80_spool_replay.py" --archive "$archive" --archive-sha 1291dd7987d3d13c070c8f0865e7effd76803f4540b8a8234288776d44fc1f8b --source-sha "$base" --run-id 20261201T094853Z-4956 --out "$HOME/SmartDish_Diagnostics/RTF04_FULL_SPOOL_REPLAY_20261201T094853Z-4956.json"
sha256sum "$out"

'@
$encoded=[Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($linux.Replace("`r`n","`n")))
& "$env:SystemRoot\System32\wsl.exe" -d Ubuntu-24.04 --exec /bin/bash --noprofile --norc -c "printf '%s' $encoded | /usr/bin/base64 -d | /bin/bash --noprofile --norc"
exit $LASTEXITCODE
