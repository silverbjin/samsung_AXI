# MVP ECM 원본 감사와 함수 계측 준비

- 기준 제품 계획 커밋 33f7f07fae92c7610f11ae24ad002e853a4c209a, 자동화 반영 762392a339f9bb2deaf70af4f7e06397ef14efbe. [성능 조사 본문](../smartdish/e/performance/MVP_ECM_CI_WSL2_PERFORMANCE_RECOVERY_EDU_KO.md)
- R00 PASS. 기존 CI ZIP 2개 CRC/SHA256, WSL2 Archive 2개 SHA256, 네 Archive 내부의 `sha256sum --quiet -c SHA256SUMS` 일치. [CI ON](https://github.com/silverbjin/samsung_AXI/actions/runs/47261093066), [CI OFF](https://github.com/silverbjin/samsung_AXI/actions/runs/47263276014)
- R01/R02 관측 분석 완료. CPU 시간의 분모와 Gazebo Server, GUI, Owner, Safety, Recorder 비용을 분리했습니다. 함수 및 스케줄러 원인 귀속은 HOLD입니다.
- R03 PASS. WSL2 raw spool 504,215/465,506 CDR 레코드 검증과 DDS /clock 해독. TO_HOME 및 ALL_ACTIVE 비교 HOLD, 양쪽 종료 RED.
- R04 진단 타이머 C++17 스모크, 전체 ECM 단위 검수 29개, Python 구문 검증 PASS. job_52773b2a7e10에서 WSL2 정지 실측 완료, 상세 ON 50.080 µs/표본 및 OFF 0호출. Server 종료 RED.
- 재실행 전에 Archive의 DDS Clock과 스레드 기록을 대조했습니다. 상세 PostUpdate 비용을 분리하기 위해 실제 Nav2를 실행하지 않는 정지 검수만 추가합니다.
