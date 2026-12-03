# P3 B1 — CI 전체 Artifact JOIN 및 원본 무결성 재확인 (전체 영수증 HOLD)

## WHY / AS-IS
PR95의 실제 B1 reviewer replay는 PASS_SCOPE_LIMITED였지만, full comparison receipt 및 CI contract/DDS artifact JOIN이 미완료. 기존 시뮬레이션을 반복하지 않고 증거를 계승한다. 사용자 제공 HEAD 문자열과 실제 PR94 HEAD가 달라 실제 조회값 9c130af749d130dfc59e4488a416a2b87c4b9d28를 사용했다. PR95 HEAD 3f12d5810865985dd2ff6ed35e1c1d688a0f265b. 기존 claim P3_B1_52f751b_300004 보존.

## J01 실제 운영 감사
SentinelX job_51d5d77a79a1 terminal failed/exit1, 558.87s, 종료 2026-12-03T01:19:22.615249Z. notifications_check running=[] orphaned=[]; PR94 진행중 CI 0. owner flock 관측 시점 available (exit0, 0.86s), durable release나 전체 호스트 프로세스 부재 증명은 아님. 실제 archive_cleanup 및 supervisor cleanup clean, forced/remaining 0. 기존 release receipt의 claim/run/PIN/release JOIN 일치. B1 run root 및 a04_live/session 목록에서 full receipt 발견 못함. stage-evidence directory file read path_not_allowed, 이전 동기 replay notification not_found. 접근 확대/우회 없음.

## J02 기존 CI 전체 JOIN PASS
CI 47011034000, repo/branch/source/attempt=1, workflow path, 실제 3 jobs completed/success 확인. Artifact ZIP 실제 다운로드, SHA256 일치 및 testzip CRC PASS:
- 15674757041 qw-common-terminal-47011034000 SHA256 cfb97d624bb5c346ecb7629cd34468a0681411a63849e25a8756ab1638decdb6 members 1
- 15674053370 qw-common-contract-47011034000 SHA256 c097e6878116b50906e858fb8e878fa3cf3c265ef2646b8d9164bad64d27e9a3 members 22
- 15673886803 qw-common-dds-tk-47011034000 SHA256 4fa526a5f6fc7b2ab8bae86cbca8b4065c038566b5303f3346d0b88c6c0d6156 members 1
Contract result source/run/request 일치, 21/21 modules exit0, reviewer log 13/13 OK(실제 신규 4개 transfer identity tests 포함). DDS actual event received4/rendered3/duplicate1/file wakeup1, goal_count0. Terminal source/run 및 contract/DDS success, product_acceptance=false, goal_pass=false. 기존 CI 재실행 없음.

## J03 원본 및 전체 비교 영수증
원본 archive 실제 WSL UNC 읽기 전용 Get-FileHash exit0(11s), 179403545 bytes, SHA256 13dc685cf3559f1c06220c72daef8102fc93fd4a6d1c3e13f221579d5b14c25f, sidecar 일치. 기존 PR95 보고서 fd42d8308af06f9b79160eaa889fa4445a0cf63c의 replay exit0, 140 files, 219331 complete ECM rows, RTF 0.3281040329398197(1964 samples), route length 6.972466183280753m, STOP/physical/safety PASS 보존. 원본 post-mission shutdown RED 유지. 전체 비교 영수증 및 해시 미확보: 이전 원격 receipt collection tool safety 차단 재시도/우회하지 않음. 기존 receipt notification unavailable, 승인 경로 조회에서 receipt 발견 못함. full fingerprint/UUID/entity set/101 points/native ratio/full JSON digest 임의 추정 금지.

## J04 PIN 분리 PASS
Runtime 52f751b10a0435e3540c2b63858a1cda2cc7f68c → reviewer 0a0687e26811aac5f2ba9d8b8961776f66c14beb ahead3/behind0, changed 6 files (reviewer/test/request/보고서 2/원장). Reviewer→기존 최신 product HEAD ahead1/behind0, 보고서+원장만. Runtime source 변경 없음. 기존 release reviewer_source_sha는 admission baseline이므로 유지. independent reviewer SHA 별도 기록.

## J05/J06 결과
J02/J04 PASS, J01 관측 확인, J03 FULL_RECEIPT HOLD. joined_arms 0, active B1 claim 유지, A1 dispatch 금지. 이 커밋은 partial evidence JOIN이며 QW_P3_B1_FULL_RAW_JOIN_COMPLETE 선언 아님. CI 재실행 0, B1 재실행 0, AI 호출 0, 권한 변경 0. 제품 및 Owner HOLD, RTF80/640×480/전체 센서/안전/ECM 동결/clean exit 유지. PR95/main 변경 없음.

## 최소 사용자 실행
WSL2 일반 사용자 터미널에서 runtime 원본을 수정하지 않고 pinned reviewer의 전체 JSON을 새로운 파일로 보존한다. 기존 성공했던 ROS Jazzy 및 Python deps 환경을 재사용. 실행 전 사용자와 자동화 담당이 Local 실행 중이 아님을 확인. 기존 checkout 변경 없이 임시 git archive 사용. 전체 JSON은 로컬 보존하고 사용자 승인 하에 비교 필요 데이터만 전달. 새 시뮬레이션/테스트 재실행 없음. 자세한 실행 명령은 아래.
```bash
(
set -eo pipefail
runtime=52f751b10a0435e3540c2b63858a1cda2cc7f68c
reviewer=0a0687e26811aac5f2ba9d8b8961776f66c14beb
run=20261203T011500Z-300004
repo="$HOME/samsung_AXI_e_product_recovery/$runtime"
archive="$HOME/.local/state/smartdish-e-product/$runtime/runs/$run/a04-live.tar.gz"
expected=13dc685cf3559f1c06220c72daef8102fc93fd4a6d1c3e13f221579d5b14c25f
test "$(sha256sum "$archive" | cut -d' ' -f1)" = "$expected"
git -C "$repo" fetch origin "$reviewer"
test "$(git -C "$repo" rev-parse "$reviewer^{commit}")" = "$reviewer"
tmp="$(mktemp -d)"
trap 'rm -rf -- "$tmp"' EXIT
git -C "$repo" archive "$reviewer" scripts src/smartdish_robot | tar -x -C "$tmp"
source /opt/ros/jazzy/setup.bash
export PYTHONPATH="$tmp/scripts:$tmp/src/smartdish_robot:${PYTHONPATH:-}"
out="$(mktemp "$HOME/P3_B1_FULL_REVIEW_XXXXXXXX.json")"
flock -n "$HOME/.local/state/smartdish-rtf-stage-evidence/delegated-d.lock" python3 "$tmp/scripts/smartdish_qw_to_return_p3_review.py" --pin "$runtime" --run "$run" --arm B1_LOADED > "$out"
python3 -m json.tool "$out" >/dev/null
sha256sum "$out" | tee "$out.sha256"
printf 'FULL_REVIEW_RECEIPT_PATH=%s\n' "$out"
)
```
명령이 실패하면 empty/partial output을 성공 증거로 사용하지 않는다. PIN/원본/전체 JSON+SHA256, prior summary 및 gate 계약 확인 후 J05/J06. 원본 tar 업로드 금지. 위 명령은 이번 원격 작업에서 실행한 것이 아니며 사용자가 로컬에서 실행할 절차다.
