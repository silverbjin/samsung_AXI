# D07 — Clock Reader 단일 변수 개발 적정성 및 실제 Owner Component 판정

## 결론
D07은 D06과 수신 경계가 달라 신규 단일 변수 검수 가치는 있었으나, 실제 Owner 격리 CDR 재생 결과 RELIABLE 단독 후보를 채택하지 않는다. 실제 Gazebo 기동/전체 주행으로 확대하지 않는다. 기존 제품 native_ingress.cpp를 55f7ee20c0764e03113e4b3b6d1edc12113e5a8b의 동일 blob으로 복원하고 후보 코드/검수 스크립트는 ee5d90db1704b8c920419c7e4c403adb2abe876d, 21cee831c9c1b1f0747b16a95cb731512c9040df 커밋에 보존한다. Force push, 안전 계약 변경, P05 성공 CI/affinity 검수 재실행 없음.

## 기존 개발 중복 제거
- P4 Python Clock hybrid: 7195 송신/5103 수신, Native batch: 7195/7194. 동일 방식 반복 금지.
- D00 기본 DDS/Loopback UDP 및 32 participant 실제 적재 CDR 양 arm 검수 재사용. D01 graph 및 D06 STOP Odom writer64/reader32 그대로 유지. 전역 DDS/SHM 변경 금지.
- 신규 범위: 기존 C++ Native Ingress Clock만 BEST_EFFORT → RELIABLE, KEEP_LAST16 유지. 기존 socket pump, Executor, 나머지 topic QoS, 유실 및 freshness fail-closed 유지. 실제 local get_actual_qos RELIABLE KEEP_LAST16 확인. 제품 실행 승인 아님.

## 실제 검수
P05 실패 원본 archive/spool SHA 대조, 4개 topic CDR 6804건(/clock 3281, contact 3323, odom 167, scan 33), 기존 IPC Reader/CRC/순서 검사 및 SocketPump 재사용. 실제 WSL2 domain231 LOCALHOST, 기존 host lock, 무주행.
| 실행 | 결과 |
|---|---|
| 최초 기존 QoS | 6697/6804, 누락107 (Clock55, Contact50, Odom2), QoS event 0, timeout |
| 최초 RELIABLE | Clock DDS event loss9, 88 수신/기록 후 fail-closed |
| 250ms 안정화 복원 후보만 | 6646/6804, 누락158 (Clock33, Contact125), QoS event0, timeout |
후보 2차는 기존 제품 settle을 빠뜨린 최초 fixture 결함을 수정한 한 번의 검수이며 동일 A/B 반복 아님. CONTROL_EOF는 timeout 후 종료 결과이며 원인 아님. 기존 337.146ms / 후보 338.515ms 최대 Clock callback 간격은 원인 후보 관측이지 executor/transport 원인 확정 아님. 첫 후보 DDS loss9와 전체 미수신 분모는 구분한다. 실제 writer depth는 graph에서 미확인이라 fixture writer depth10은 가정. 원본 Recorder 수신 CDR을 재생한 것이므로 실제 publisher 발행 분모는 아님.

## 다음 판단
D07 RELIABLE-only 후보 종료. 근본 원인 UNPROVEN, strict D04 HOLD, D06 기존 완화 범위 보존. P05 미측정, RTF80 미달, 제품 인수 HOLD. 동일 CDR replay, QoS 무작위 변경, 새로운 진단 프레임워크 개발은 동결. 실제 기동 검수 및 기존 P02 성능 경로 중 가장 작은 후속 조치를 원본 근거로 결정한다. 가설 검증 없이 전체 주행 재시작 금지. 현재 실행 권한 없음.

증거: docs/reports/smartdish/e/performance/evidence/mvp_i3_preparation/i5_p05_d07_clock_replay_initial.json, docs/reports/smartdish/e/performance/evidence/mvp_i3_preparation/i5_p05_d07_clock_replay_settle.json, docs/reports/smartdish/e/performance/evidence/mvp_i3_preparation/i5_p05_d07_clock_reader_review_20261206.json.
