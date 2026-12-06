# P05 원본 CI JOIN 및 실제 Owner Component 검수

- 기존 CI 47585301665 / 47585301657 재실행 0회. ZIP 3개를 직접 다운로드하여 SHA256/CRC/중복·경로 및 source/run/attempt를 검사했다. G01 terminal receipt가 component result.json SHA256에 일치. Owner에서 CI source script SHA256도 일치.
- Component 로그 55건, G01 로그 200건(로그에 기재된 test count 합산, 중복 제거 수 아님). P05 이름의 전용 CI test는 관측되지 않았으므로 실제 Owner compiled harness를 추가했다.
- SentinelX Free host DESKTOP-EDHHFAG, WSL2 Ubuntu-24.04, CPU 16 / 8 SMT pairs. 기존 delegated-d.lock 독점 획득, P05 probe 컴파일. 실제 helper CPU 14, solver test thread CPU 15, 비대상 mask unchanged. 초기 harness 공유 라이브러리 오류는 Jazzy setup 환경 로드로 해결. 실제 Gazebo solve/전체 주행 증명은 아직 아님.
- 실행 승인은 CI PIN을 직접 첫 부모로 요구한다. 관측 원장만 변경된 기존 HEAD를 두 번째 부모로 보존한 exact release 3eb3198d1eaa4fa69a9a6d96393ed7de5d2d3e0f; force push 없음. 기존 Owner release() 검수 PASS, first-parent diff는 release/ledger 두 파일만 허용. 실행 코드/안전 계약 변경 없음.
- P05 run 20261206T065100Z-432, SentinelX job_1686bc2c8a1e dispatch 확인. P02 기준으로 mask [12,13] → [12,13,14,15]만 확대. P03/P04 OFF, Bullet/1ms/MPPI1500/STOP/DDS 유지. 같은 host 중복 실행 금지.
- DDS root cause UNPROVEN, strict D04 HOLD, RTF80 및 제품/Owner 인수 HOLD. 다음: 실제 종료 원본 독립 JOIN 및 P02 비교. 현재 실행 결과 미확정.

증거: `docs/reports/smartdish/e/performance/evidence/mvp_i3_preparation/p05_component_join_20261206.json`.
