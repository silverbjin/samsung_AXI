# ECM 정지 GUI 요인 검수와 I2 후보 개발 재개

- 기준 R05 실행 Source ec4d965929e09fc392e7008458305ca696bbc37d, SentinelX job_cf86b64cd0af. [교육용 보고서](../smartdish/e/performance/MVP_ECM_CI_WSL2_PERFORMANCE_RECOVERY_EDU_KO.md)
- 정지 헤드리스 원본을 재사용해 Gazebo GUI만 더한 WSL2 ON/OFF를 실행했습니다. 동일 Observer 바이너리, World·로봇·적재, GUI 설정을 재사용했습니다. GUI RTF 85.6725%→87.7308%, +2.0583%p. GUI 종료 정상, Server -11 RED.
- 동일 CI 또는 3구간 제품 A/B 추가 검수 없이 시점·수신률·별도 GUI 요인 가설을 비교했습니다. 정지 GUI 조건의 +3%p 미달로 지금의 ECM 진단 후보의 제품 승격을 보류합니다. 통합 주행의 역전 원인은 OPEN입니다. [이슈](../issues/2026-12-04_MVP_ECM_WSL2_RTF_DIRECTION.md)
- 원래 A_ON Archive의 생성 BT와 Nav2 YAML로 I2 기존 가공 함수를 실자료에 적용했습니다. batch_size 2000→1500만 변경됩니다. Live Readback, 신규 주행, 후보 실물/안전 검수는 NOT_RUN이며 Candidate Admission 개발 상태로 복귀했습니다.
