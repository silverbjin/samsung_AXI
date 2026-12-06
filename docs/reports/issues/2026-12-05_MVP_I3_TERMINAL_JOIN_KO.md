# MVP I3 종료 이후 활성 Claim 잔류

- 현상은 종료된 SentinelX Job의 Claim 잔류와 컴포넌트가 성공한 I3-C/I4의 CI 대기입니다. [정지 JOIN](https://github.com/silverbjin/samsung_AXI/commit/e7091ebef512375d658bec920b1e7c0fcb020704)과 [Claim 종료 커밋](https://github.com/silverbjin/samsung_AXI/commit/dca7210de4d1557302fdd360c230fb3f19e4186b)을 대조했습니다.
- 최초 단절은 Local ACK 이후의 독립 QA 반영과 제품 원장 전이입니다. [CI 47446884176](https://github.com/silverbjin/samsung_AXI/actions/runs/47446884176)의 terminal은 컴포넌트 성공 시 I3 대기 상태와 무관하게 G01 공통 후속 경로를 출력했습니다.
- 기존 Level 5 Relay에 범위 한정 정지 receipt 및 컴포넌트 전이를 구현했습니다. 원본을 고정하고 원장에 이벤트 ID를 남기면 제품 커밋과 자동화 원장 커밋 사이에 중단돼도 동일 실행을 재개할 수 있습니다. 기존 정지 종료 RED와 원본 exit code를 유지하고 제품 인수·주행 승인을 분리했습니다.
- 기존 실제 Job의 영수증과 CI ZIP으로 재검수했습니다. 프로세스 중단 뒤 자동화 원장의 Claim 종료 복구와 중복 쓰기 0회, I3-C/I4 승인 준비 전이는 PASS입니다. 신규 Local 종료 통지부터 독립 원본 검수 완료까지의 운영 실증과 실제 주행은 NOT_RUN입니다. [경과 보고서](../tasks/2026-12-05_MVP_I3_LEVEL5_TERMINAL_KO.md)
