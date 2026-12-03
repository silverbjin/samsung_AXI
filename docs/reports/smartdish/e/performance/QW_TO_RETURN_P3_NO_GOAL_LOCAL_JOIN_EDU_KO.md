# P3 CI 및 Owner WSL2 NO_GOAL — 디버깅·검수 JOIN

## CI와 Local 분리
- source PIN 9a1be2da35e263856728f5965dc40436a360cd73; 공통 CI 46997346232 completed/success 직접 재조회. 기존 원장의 10개 runtime 단위 및 contract/DDS-Tk/terminal PASS 기록, artifact 검증 기록 보존.
- CI는 실제 WSL2 GUI 종료 PASS의 대체 증거가 아니다. 이후 기능 변경은 CI 검수 → 동일 PIN Local WSL2 검수 → 원본 독립 JOIN 순서.
- 첫 Local 시도 job_132f0bbfbbf8: cwd/CRLF 오류로 runtime 미실행. corrected wrapper job_ee5c18b96ee6: 6/6 ROS packages, Observer build 및 installed bytes match, 실제 NO_GOAL readiness 도달.
- 종료 2026-12-03T00:18:53.172796+00:00, 103.49s, exit 1. SHA256 재계산 b970aaf2165fe1b9434be0675df14c348f33fe134448ceee8c0eaa8cc845cb7f, tar 내부 인덱스 125/125 일치. 터미널 receipt source/run 일치. lock available, 잔존 없음.

## 독립 원본 재생
- raw_stop 143/143 unique callbacks, nav_events 0, direct velocity 0, 동일 source/run/profile, raw hash 및 startup entity receipt hash 일치.
- 초기 전체 trace 무간격 검사에서는 0.3s 초과 간격 2건으로 실패. 기존 STOP 계약과 동일하게 각 간격에서 dwell 재설정(0.360733121s, 0.439902562s), 최신 연속 stop 1.322880176s >= 1.3s, 마지막 sample age 0.025943651s <= 0.3s. 임계값 변경 없음. CM active, CM sole cmd_vel, velocity smoother, 단일 clock, 실제 table 3/tray 0. NO_GOAL readiness 한정 PASS.
- 정상 종료 FAIL: P3_SHUTDOWN_RED, gazebo-3 Segmentation fault; ECM complete 26863, gaps 0, 마지막 line 26865의 8/38 fields, lifecycle ACK 3/3, 모든 writer 종료, 잔존 0. 과거 종료 장애와 동일 증상이며 근본 원인 재확정 아님.
- 기존 ECM 추가 개발 동결, 종료 RED 유지. ROUTE hard block 해제하지 않음. 제품 인수/main merge HOLD, 신규 simulation 없음. 동일 실패 무의미 반복 금지. 진단 전용 후속 admission 설계가 필요하면 제품 정상 종료 및 안전 기준을 변경하지 않고 별도 검토 후 활성화.

## 판정
CI component PASS / Local actual readiness PASS (diagnostic only) / Local terminal FAIL / P3 route NOT_RUN / Product acceptance HOLD.
