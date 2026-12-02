# R08 640×480 Trigger BAAB 최종 JOIN

- 원본 실행 PIN: 25ec874b54dd4428dcdc1ea6061be38146a01e3b
- 독립 검수 PIN: 3d95ebbd2c5387c4428bb6b67a3b6f6b853a6f60
- SentinelX job_c63258c44c73, 종료 2026-12-02T15:16:27.132814+00:00, wrapper exit 0, 1018.08s.
- HEAD lease 4577604aad9c6f0bde462c7d8a3820b48b110f11; delegated-d.lock 획득 가능, 조회한 Gazebo/RViz/ROS 프로세스 없음.

| Run | Mode | Native RTF | 실제 재계산 SHA256 | 내부 파일 |
|---|---|---:|---|---:|
| 20261202T135132Z-1177450 | TRIGGERED | 45.8904% | f1e735a5d18fb3739e02f7e473dbe7cd868af79274b2ee940299cb3c465c655f | 151 |
| 20261202T144034Z-1208411 | BASELINE | 46.0872% | 177495a0163908a16753735fbd32ee00d4d4a3080a853ad127cb65fed7ac1b3f | 150 |
| 20261202T145934Z-1232082 | BASELINE | 45.7901% | fdbf6d5bbab87101c14d1377d36a3f24caafe1e62268bf7d1a97ba00da321bbc | 148 |
| 20261202T150755Z-1232083 | TRIGGERED | 45.5832% | 4ee23f53a56faded8843224d3189af790e4be5d00856d7c6771a850ea2dd45a0 | 151 |

4/4 SHA256 일치, 독립 RAW_STOP_DWELL_REPLAY_PASS 4/4, 내부 파일 검수 기록 600개. 환경 fingerprint 동일. 연속 45.9386%, trigger 45.7368%, 차이 -0.20181%p, drift 0.30718%p. TO_RETURN 차이 -0.30533%p. DDS 수신 1102/1112 대 1/1, Native 발행 완전성은 미확인. 진단 결과 HOLD_DRIFT_OR_EFFECT; 제품 trigger 활성화 금지. 종료 RED 유지(ECM 추가 개발 동결), B 최종 QA 및 인수 HOLD.

P0는 같은 원본의 전이/접촉/CPU 분석만 수행하며 새 시뮬레이션을 실행하지 않는다. 제품 센서, 640×480 및 안전 계약 보존.
