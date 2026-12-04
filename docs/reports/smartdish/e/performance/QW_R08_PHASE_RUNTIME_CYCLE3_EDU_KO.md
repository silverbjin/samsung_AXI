# QW08 Cycle 3 — 실제 E 제품 경로의 phase-aware OFF 후보

- 기존 640×480 센서 보존 baseline과 trigger 후보를 동일 PIN에서 명시적 모드로 분리. 기본 모드와 AI ON 불변.
- 기존 승인된 WSL2 AI OFF 개발 검수 프로필에서만 opt-in 허용. 시작 RGB gate는 trigger 모드에서만 실제 transport/observer/quiet 확인으로 분리하며 RGB 원본을 합성하지 않음.
- A의 실제 LOAD journal, Nav2 도착 UUID, T03, STOP, CM, 실패/취소 여부를 재검증. 기존 20초 transfer deadline 안에 fresh RGB를 수신하고 독립 DDS observer SHA 일치 후 ACK; 오류 시 기존 fail-closed 경로로 전파. 새 cmd_vel/AI/서비스 토픽 없음.
- 640×480 RGB 원본 및 독립 DDS 관측 trace 보존. DDS reported loss와 관측 coverage 검수는 native GZ 전체 발행 무손실 보증이 아님. 원본 GZ 관측 및 archive 독립 리뷰/동일 조건 비교는 후속 과제.
- 실제 E runtime/RTF 미검증; 일반 인수 verdict를 진단 후보로 제한. ECM RED 유지, 최종 인수 HOLD.

## Cycle 3 CI 종료 JOIN
- 3aae4c64ef6fb6959160a75a86becbedd3a7387c, run 46893685110: 15/15, 3/3 jobs, ZIP 3/3 SHA256/CRC 및 source/run/result 직접 검증. A Nav L0/L1, A+D 및 모델 없는 AI CI도 SUCCESS.

## Cycle 4 — 독립 증거와 비교 실행 후보
- 기존 intake 원본 TAR/sidecar/full index 검증, raw stop, 실제 LOAD/UNLOAD 서비스 로그와 journal, capture 이전/이후 순서, 독립 DDS 관측, RTF native/steady 시계 재검산을 결합. native Gazebo 전체 발행 완전성 및 최종 B QA는 여전히 미완료.
- 동일 PIN/센서/설정/렌더러/패키지/지도/observer 바이너리 비교. BAAB 순서, 각 arm 독립 리뷰 후 다음 arm, 안전 실패 또는 불일치 시 중지. 2회는 비교 진단만, 4회 drift≤3%p 및 ALL_ACTIVE 효과≥3%p 평가. 기존 RTF80 및 최종 인수 기준 완화 없음.
- 실제 WSL2 실행 전 CI 및 SentinelX admission 필요. 기존 ECM RED는 원본 보존, 해당 RED에서만 metric 진단 허용. 새 제어 권한 없음.

### Cycle 4 CI 및 실제 WSL2 dispatch
- PIN `3461c0101cd02f262f8d5e0748c6eff09a51e049`, CI [46894670104](https://github.com/silverbjin/samsung_AXI/actions/runs/46894670104): 21/21 tests, 3/3 jobs, 3/3 ZIP SHA256/CRC/content 독립 JOIN. WSL2 6 source compile, 10 R08 tests PASS. 원격 PowerShell CRLF/인용부호 오류는 Python 직접 argv 전달로 해결. 기존 제품 프로세스 없음 확인.
- SentinelX job `job_64b83790847e` 접수, 첫 TRIGGERED run `20261202T134650Z-1159550`. 실제 원격 state.json RUNNING, Owner 원본 증거 디렉터리 생성 확인. 아직 실제 startup_phase 및 주행/trigger/RTF 증거 없음. 새 job 중복 실행 금지. 원본 결과 JOIN 전 성공 판정 금지.
- BAAB route는 각 arm 원본 archive 검수 이후 다음 arm 진입. 안전/증거/환경 불일치 시 HOLD; 기존 ECM 종료 RED는 명시적 진단 범위에 한함. 독립 최종 B QA 및 Owner 인수 HOLD.

## Cycle 5 — 첫 실제 실행 RED 및 원인 수정
- 실제 run `20261202T134650Z-1159550`, SentinelX terminal exit2 / Owner exit1. 실제 ros_gz_bridge의 Bool→Boolean bridge 생성 확인, 그러나 동기 `gz topic -i` 2초 timeout으로 READY 실패. 주행 goal 0, trigger 0, image 0. 원본 archive SHA256 `68452bc7d7a9ae5b32afdfb948456aa4d7671420e0c0e6017db382be7d2ddbb2`, observer 18 rows/no loss, joined, cleanup exit0/forced false. 기존 reviewer는 capture 미존재를 먼저 보고했으므로 첫 실제 오류를 우선 보고하도록 변경.
- 해결: A executor에서 blocking GZ discovery 제거. 기존 startup budget 유지, 비차단 read-only child 최대 3회, attempt 8s 및 bounded cleanup, 실제 GZ subscriber Boolean 확인. 단순 timeout 완화가 아니라 STOP/센서 callback 실행을 방해하지 않는 구조로 변경. Trigger 미발행, 안전 조건 불변. CI/실제 재검수 전 PASS 아님.

### Cycle 5 재검수 dispatch
- 수정 PIN `25ec874b54dd4428dcdc1ea6061be38146a01e3b`, CI [46895733875](https://github.com/silverbjin/samsung_AXI/actions/runs/46895733875): 23/23 tests, 3/3 jobs, 3/3 ZIP SHA256/CRC/content 독립 JOIN. WSL2 신규 runtime 6/6 tests, changed source compile 2 PASS.
- 첫 RED job terminal 및 실제 원본 보존 후 SentinelX retry `job_a8a79d2e9046` 접수, 첫 TRIGGERED run `20261202T135132Z-1177450`, 실제 원격 state RUNNING 및 Owner evidence root 생성. 아직 전체 runtime/RTF/독립 B QA 미완료. 중복 dispatch 금지.

## Cycle 6 — 실제 Trigger 전체 미션 및 원본 QA 복구
- 실제 retry `job_a8a79d2e9046`, run `20261202T135132Z-1177450`: Nav/STOP 3/3, 640×480 RGB 1장, load event 85.725s, frame 85.767s(sim), DDS observer 0 reported loss, 정상 cleanup. 기존 ECM RED 유지. archive SHA256 f1e735a5d18fb3739e02f7e473dbe7cd868af79274b2ee940299cb3c465c655f.
- QA E_TAR_LIMIT 원인: raw.spool 556728737 bytes >400MB 기존 per-member limit. 총 확장 746422380 bytes <1GB. R08 전용 intake에서 exact raw.spool만 최대 800MB, 다른 파일 400MB 및 전체 1GB/3000개/경로·타입·전체 index 제약 유지. streaming SHA256 사용. 기존 성공 주행 재실행 대신 원본 archive 재검수. 최종 B QA 불변.

### Cycle 6 independent JOIN and comparison resume
- Reviewer `9e452fd4a843c82d76bd8ae3eecee62897f6cb50`: original TAR sidecar + 151 indexed file hashes PASS, raw STOP replay PASS, actual LOAD/UNLOAD + RGB identity + DDS coverage PASS; TO_TABLE 59.2162%, TO_RETURN 33.7972%, TO_HOME 58.4195%, ALL_ACTIVE 45.8904%. No final B QA, ECM RED retained.
- Found session-specific absolute BT path in actual Nav2 YAML. Verify original YAML SHA and both BT SHA before normalizing only that path to BT content SHA; prevents false mismatch between runs without hiding config changes.
- Resume route reuses original TRIGGERED B1 via fresh independent review; runtime pin stays 25ec874b54dd4428dcdc1ea6061be38146a01e3b. Reviewer changes allowlist and clean checkout enforced. Remaining A1/A2/B2 proceed only after each original archive JOIN; no repeat of successful B1.

### Cycle 6 comparison resume receipt
- Reviewer `8240fffbc6988a6f9bdd6dab8145a89b85de4308`, [CI 46905040117](https://github.com/silverbjin/samsung_AXI/actions/runs/46905040117) 25/25 tests, 3/3 jobs, 3/3 ZIP SHA256/CRC/source/run/content. WSL2 reviewer tests 8/8. Actual original B1 re-review 151 files PASS; verified diff limited to reviewer, route, test, report, state, request. Product source pin unchanged.
- SentinelX job `job_9430d389145a` actual state RUNNING, B1 original reused and JOIN PASS, baseline A1 run `20261202T144034Z-1208411` dispatched. A2 and B2 gated by independent JOIN; no new RTF effect claim. ECM RED and native GZ completeness/final B QA HOLD.

### Cycle 7 — A1 terminal, R08 continuation and next priority
- job_9430d389145a exited 2; A1 completed full mission and independent ECM motion review 67,673 loaded steps, camera received 1102, 0 reported loss. Exact existing post-mission gazebo-3 crash; first error E_LAUNCH_CHILD_EXIT_UNPROVEN, original RED retained. Reviewer classification limited to exact known error, paused clock, lifecycle ACK 3/3, cleanup, exact child fault, ECM motion PASS for launch error. No acceptance relaxation. Reuse original B1/A1; remaining A2/B2 only after matched diagnostic join.
- User selected QW_TO_RETURN_PAYLOAD_PHYSICS_BOTTLENECK after R08 terminal join; see docs/plans/QW_TO_RETURN_PAYLOAD_PHYSICS_BOTTLENECK_KO.md.

### Cycle 7 verified pair and repeat dispatch
- Independent actual original B1/A1 JOIN: 151+150 file hashes, normalized runtime fingerprint equal; shutdown RED retained for both. A1 1102 frames vs B1 1, no reported DDS loss. A1/B1 (%) TO_TABLE 59.9724/59.2162, TO_RETURN 33.9132/33.7972, TO_HOME 58.2787/58.4195, ALL_ACTIVE 46.0872/45.8904. Pair effect -0.1968pp, not replicated. All windows >80 samples. No claim of final improvement.
- Reviewer 3d95ebbd2c5387c4428bb6b67a3b6f6b853a6f60, CI [46908757808](https://github.com/silverbjin/samsung_AXI/actions/runs/46908757808) 26/26 tests, 3/3 jobs, three actual ZIP SHA256/CRC/identity/content verified, WSL2 reviewer 9/9. Source remains 25ec874b54dd4428dcdc1ea6061be38146a01e3b.
- Actual new SentinelX job `job_c63258c44c73`, B1/A1 rejoined, A2 `20261202T145934Z-1232082` RUNNING, B2 gated by A2 review. User priority queued, no payload experiment dispatched. R08 terminal join first. All final acceptance flags false.
