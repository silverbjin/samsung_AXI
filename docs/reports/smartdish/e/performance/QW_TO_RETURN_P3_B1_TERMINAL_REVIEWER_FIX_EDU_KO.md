# P3 B1 localization 복구 실제 검수 및 독립 reviewer 오류 수정

- runtime PIN 52f751b10a0435e3540c2b63858a1cda2cc7f68c, job_51d5d77a79a1, run 20261203T011500Z-300004, 2026-12-03 10:19:22 KST 종료, 558.87s, exit1.
- Localization startup ACK 1회, 0.3283s, 3/3 actual Nav2 SUCCEEDED, LOAD/UNLOAD ACK 2/2, route_complete true, nav_quiescent true, raw evidence receipt 보존. 최종 Gazebo shutdown RED, 잔존 0. 제품 인수 아님.
- 독립 reviewer 실행: tar intake, terminal scope, STOP audit 및 safety replay 뒤 transfer ACK 검사에서 KeyError destination_id. 제품 contract의 ACK는 destination_id를 포함하지 않는다. immutable journal request와 navigation receipt에 실제 destination/UUID/leg/request_id가 존재한다. receipt run_id는 a04-<run>-candidate, stack_id는 해당 세션:T03. 실제 contract를 반영하여 identity 검수를 교정하며 request/ACK 공통 필드, receipt source/scene run/UUID/목표/정지 검수를 유지한다. 신규 테스트 4개 추가.
- 이전 B1 실행을 반복하지 않는다. reviewer-only 수정 PIN CI→Local 단위 검수→동일 기존 archive 재생. 실제 full reviewer JOIN과 Native RTF 수치는 아직 HOLD. Runtime PIN 유지, 독립 reviewer PIN 별도 기록. ECM 동결 및 최종 제품 clean-exit 유지.
- 중간 작업 완료마다 교육용 md + 결과 원장 커밋, 보고 목적으로 작업 중단 금지.
