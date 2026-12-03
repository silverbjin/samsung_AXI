# P3 실제 GUI B1 진단 주행 출고

- PIN 0717875bad1a35ae54c9c227ac83d07065fff534, CI 47006398063, 20 modules PASS, driver 9, runtime 12, reviewer 9 tests PASS. 실제 ZIP 3개 SHA/CRC 및 source/run/log 검증.
- Local WSL2 첫 사전 검수는 PowerShell→WSL bash 변수 전달에서 tar -C 인자 누락(exit64), simulation 미실행. 동일 PIN의 직접 WSL 명령/별도 detached checkout으로 재검수: 30/30 tests PASS (POSIX flock 포함), shell syntax/py_compile PASS, exit0 3.65s. 원격 HEAD 및 owner lock available/잔존 시뮬레이션 없음 확인.
- P3_ROUTE_ADMISSION_V2 및 원본 NO_GOAL readiness 보존. B1_LOADED 20261203T005237Z-300003 한 arm claim, GUI OFF 전용, final owner HOLD. Native/ECM/STOP/CM/transfer raw independent review 및 동일 조건 확인 전 다음 arm 실행 금지. 알려진 종료 RED는 제품 FAIL로 유지.
