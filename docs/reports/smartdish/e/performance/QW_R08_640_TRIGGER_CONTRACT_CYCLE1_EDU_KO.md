# QW 공통 CI JOIN / R08 계약 회복 — 2026-12-02

- CI run 46876818044, source 38da1c1d75a0632e1417d790c18c2582c191f8ae: 3/3 jobs, 9 modules, 44 tests PASS. ZIP 3개 직접 다운로드 SHA256/API digest 일치, CRC 및 내부 receipt 확인. 실제 DDS/Tk 4 수신/3 렌더/1 중복 제외/1 wakeup/0 goals. 원장 JOIN f4bf6070f239184bd7f262bc1c961a5a5aed1301.
- R08 reviewer의 320×280 고정과 ProductRuntime.arm_verified의 startup RGB 의존 확인. 640×480 기본 reviewer, 명시적 과거 320 옵션, SDF exact trigger-only 변경 테스트 추가. 기존 FrameCache/CaptureStore와 제품 launch/안전/transfer/startup gate 불변.
- CAMERA CI JOIN 이후 phase-aware startup 및 실제 post-LOAD capture/observer/B QA 통합 필요. 동일 조건 RTF 비교 전 제품 활성화 금지. ECM RED 보존. 실제 런타임 미검수, 최종 HOLD.

## Cycle 1 종료 증거
- CAMERA CI 46888493876, PIN cfa8eee67b8f41f2b05e95acdd4a08ebe4896cb4: 3/3 jobs, 10/10 camera tests, 3/3 ZIP SHA256/CRC/content 검증. 원장 JOIN d1e30c8073a26475f6a8257dc5e19cbb59cd8bd0.

## Cycle 2 — 실제 E 실행기 센서 계약 복구
- 실제 `smartdish_a04_no_goal.py`에는 E 제품의 FRONT_OFF 무조건 활성화가 남아 있었다. 기존 46.51% 등은 역사적 진단값으로 보존하고 신규 640 baseline에서는 모든 기존 센서 유지.
- 실제 E runner는 이제 생성된 SDF를 읽기 전용 검증하고, 전방 RGB 30Hz/트레이 RGB 5Hz 640×480/GPU LiDAR 10Hz 조건을 검사한다. 원본 SDF hash 불변 및 FRONT_OFF/이미 trigger 적용된 baseline 거부 테스트 추가.
- 아직 실제 Trigger 활성화하지 않음. startup은 실제 RGB frame에 의존하므로 별도 phase-aware 계약과 독립 B 검수 필요. 이때 기존 RGB startup evidence를 가짜 값으로 대체하지 않는다. 센서 보존 baseline과 triggered 동일 조건 대조 필수.
- SentinelX DESKTOP-EDHHFAG ping PASS, Free active slot 1/1. 기존 scheduled reconciliation 조회 API는 404; 자동 재개 end-to-end 입증되지 않음. 새 권한/유료 서비스 요청 없음.

### Cycle 2 종료 JOIN

- Source `ad35cd1d22494430448d623f41855f692fcefeff`, CI [46889589188](https://github.com/silverbjin/samsung_AXI/actions/runs/46889589188): 3/3 jobs, 11/11 tests.
- Artifact 3개 직접 다운로드, ZIP SHA-256/CRC 및 내부 source/run/profile/result 확인. DDS/Tk 4 received, 3 rendered, 1 duplicate skip, 1 wakeup, 0 goals.
- 전방/트레이/LiDAR 보존 baseline 정책 검수 PASS. 실제 Gazebo 제품 RTF 측정 및 trigger 런타임 연결은 아직 미실행. 기존 RED 증거 및 최종 HOLD 유지.
