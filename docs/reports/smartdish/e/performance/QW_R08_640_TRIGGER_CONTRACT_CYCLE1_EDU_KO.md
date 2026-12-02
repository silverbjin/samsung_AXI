# QW 공통 CI JOIN / R08 계약 회복 — 2026-12-02

- CI run 46876818044, source 38da1c1d75a0632e1417d790c18c2582c191f8ae: 3/3 jobs, 9 modules, 44 tests PASS. ZIP 3개 직접 다운로드 SHA256/API digest 일치, CRC 및 내부 receipt 확인. 실제 DDS/Tk 4 수신/3 렌더/1 중복 제외/1 wakeup/0 goals. 원장 JOIN f4bf6070f239184bd7f262bc1c961a5a5aed1301.
- R08 reviewer의 320×280 고정과 ProductRuntime.arm_verified의 startup RGB 의존 확인. 640×480 기본 reviewer, 명시적 과거 320 옵션, SDF exact trigger-only 변경 테스트 추가. 기존 FrameCache/CaptureStore와 제품 launch/안전/transfer/startup gate 불변.
- CAMERA CI JOIN 이후 phase-aware startup 및 실제 post-LOAD capture/observer/B QA 통합 필요. 동일 조건 RTF 비교 전 제품 활성화 금지. ECM RED 보존. 실제 런타임 미검수, 최종 HOLD.
