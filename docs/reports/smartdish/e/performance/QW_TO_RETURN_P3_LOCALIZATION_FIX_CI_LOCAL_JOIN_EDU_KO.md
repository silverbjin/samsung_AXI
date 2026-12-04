# P3 localization 복구 CI·Local 사전 검수 JOIN

- 기존 B1 run 300003 원본 내부 71/71 SHA 검증. map_server response timeout, Goal 0, 잔존 0. 실패 원본 보존.
- 수정 PIN 52f751b10a0435e3540c2b63858a1cda2cc7f68c / CI 47008730235 success, 21/21 modules, localization 6/6, driver 9/9, runtime 12/12, reviewer 9/9. Artifact 3/3 ZIP digest/CRC 확인, contract 및 terminal source/run 일치.
- 실제 Local WSL2 동일 PIN detached checkout, 36/36 tests, compile/shell syntax PASS, owner flock available. 실행 전 사전 검수이며 실제 주행 결과 아님.
- B1 새 claim 20261203T011500Z-300004; 이전 release 무효화. P3 진단만, 기존 제품 종료·안전·센서 계약 유지, 제품 인수 HOLD. CI 통과 뒤 변경된 Local 검수만 진행.
