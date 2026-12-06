# A03 UI 이벤트 시간 조회 수정 및 run502 원본 재사용

- UI 요청 본문 대신 원본 이벤트 객체에서 steady_s 조회. 모드 테스트 6개 및 실제 UI/DDS/FSM 원본 replay PASS. 시간 순서 및 READY 조건 유지.
- run502 archive 173파일 SHA256 검증. 전체 주행 3/3, STOP 3/3, LOAD/UNLOAD, Pose 재결합 1회, 독립 물리 step 87945 및 적재 35717 PASS. Native RTF 94.73/84.89/94.71/90.07%. 원본 FAIL/exit1 보존.
- 정식 Owner reviewer INTAKE PASS, MANIFEST HOLD(OWNER_MANIFEST_RUNNER). Native Raw 최종 receipt 미생성, offline TF clean supervisor 조건 미충족. RTF06, Shadow, RTF80 정식 원장 게이트 미통과. 별도 UI replay로 runtime exit0을 대체할 수 없다.
- 기존 I5 CI 47674140861 exact source qualification, UI 테스트 6개 PASS. 기존 물리/성능 최적화 및 safety 계약 변경 없음.
- 다음: 수정된 소스의 정식 실행 종료 증거와 독립 QA 확보. 원본 재실행은 하지 않으며 새 PIN/ID로만 가능. 정식 제품 인수 HOLD.
