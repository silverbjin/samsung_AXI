# MVP I3 종료 처리 Level 5 연결

- 기준 커밋은 자동화 `dca7210de4d1557302fdd360c230fb3f19e4186b`, 제품 `4cf1619879905d2429a55c973390d52e28b5ebcd`입니다.
- 기존 Relay에 `mvp_i3_terminal`을 추가했습니다. 독립 검수된 정지 receipt 또는 I3-C/I4 컴포넌트 CI를 확인한 뒤 제품 원장에 먼저 종료 이벤트를 기록하고 자동화 원장에 같은 이벤트를 반영합니다. 두 브랜치 갱신은 각각 예상 HEAD에 대한 빠른 전진이며, 제품 커밋 뒤 중단되면 재호출로 미완료 원장만 갱신합니다. 종료 처리 결과에는 Local 실행 권한이 없습니다.
- 기존 `gh api` 아티팩트 검증을 재사용했습니다. 공통 G01 영수증은 원본으로 보존하고 컴포넌트·terminal Job, SHA256·CRC, I3 테스트 로그, WSL2 빌드와 CI 소스 간 변경 파일, 제품의 I3 대기 상태를 대조해 I3 전이를 결정합니다. 한 번 더 주행하거나 공통 G01 결과를 덮어쓰면 이 경계를 검증할 수 없습니다.

| 검증 | 결과 |
|---|---|
| `python3 -m unittest discover -s tests -p 'test_smartdish_mvp*.py' -v` | 22개 PASS |
| SentinelX `job_31a7fb6d7cef`의 기존 terminal·독립 reviewer 파일 | 기존 제품 JOIN과 SHA256 일치. 제품 기록 뒤 프로세스 종료, 별도 프로세스에서 Claim 종료 복구, 동일 receipt의 추가 기록 0회 |
| [기존 CI 47446884176](https://github.com/silverbjin/samsung_AXI/actions/runs/47446884176) | ZIP 두 개의 SHA256·CRC와 두 Job을 확인. `READY_MVP_I3_C_I4_INTEGRATED_ROUTE_ADMISSION` 전이 PASS |
| 새 Gazebo·ROS·WSL2 정지 또는 전체 경로 실행 | NOT_RUN |

운영 호출은 기존 Relay에서 `producer_kind=mvp_i3_terminal`과 `producer_run=<component run>`을 사용합니다. 정지 receipt는 `receipt_event_id=<SentinelX Job>`와 `receipt_commit=<제품 브랜치의 독립 검수 커밋>`을 사용합니다. 같은 이벤트 ID를 다시 전달해 복구하며 새 주행의 동시 실행을 허용하지 않습니다. [문제 해결 보고서](../issues/2026-12-05_MVP_I3_TERMINAL_JOIN_KO.md)

[기존 Relay 실증 47455971184](https://github.com/silverbjin/samsung_AXI/actions/runs/47455971184)에서 정지 검수의 이미 닫힌 결과를 제품·자동화 양쪽 종료 저널에 반영했습니다. 이전 종료 기록만 제품 원장에 추가된 경우에는 전체 소스가 동일하고 나머지 제품 상태가 정확히 일치하는지 검증해 기존 컴포넌트 CI를 재사용합니다.

- [정지 receipt 중복 재수신 47456212963](https://github.com/silverbjin/samsung_AXI/actions/runs/47456212963) 성공. 실행 전후 제품과 자동화 브랜치 HEAD가 일치해 추가 원장 쓰기 0회를 확인했습니다.
- [I3-C/I4 CI 재사용 47456266447](https://github.com/silverbjin/samsung_AXI/actions/runs/47456266447) 성공. [제품 JOIN 커밋](https://github.com/silverbjin/samsung_AXI/commit/45dc9b2b7666575e1cf7b689d812145e63ac4a6b)과 [자동화 JOIN 커밋](https://github.com/silverbjin/samsung_AXI/commit/2e18af531e42f521b8efdaf8be1967262eaf461a)에 승인 준비 상태를 기록했습니다. 기존 Local·QW 전송과 정합성 회귀 40개 PASS. 신규 주행과 원본 독립 검수의 자동 기동은 NOT_RUN입니다.
