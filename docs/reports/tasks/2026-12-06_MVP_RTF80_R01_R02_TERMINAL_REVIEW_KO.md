# RTF80 R01/R02 실제 실행 종료 및 후보 선정

R00: 기존 CI PIN과 런타임 diff 0, MPPI 1500 원장 정정. R01은 별도 기동이 아닌 P05 실제 pre-goal gate 재사용. R02 unchanged runtime 한정 retry 433, 기존 P05 CI 및 affinity component 재실행 없음.

- Job job_46e00d2cfa3b, duration 117.82s, exit 1. Localization/Nav2 startup ACK, R01 ARCH_STARTUP_DATA_CHILD, native /clock DDS_MESSAGE_LOST 23, received=committed=78, clock callback74. Goal/direct velocity 0. Startup admitted 없음. 기존 안전 게이트 유지.
- 독립 raw Recorder 2280/2280, drop0, clock1061. 원본 archive/spool 및 CDR 행 SHA 확인. DDS event 128.618448871s 전후 독립 clock 24.930→24.931s (wall 1.249ms), Safety 마지막 stamp 24.738s (192ms 차이). 전체 clock 전송 정지 증거 아님. STOP Odom 1446=1302+144 pending, loss/overflow0, max FIFO144/256, max consume delay1.527s. Native odom freshness와 contact startup 조건 미충족 유지. 원인 확정 불가.
- P05/432 clock loss37, P05/433 loss23 동일 pre-goal 수신 경계 재발. D07 RELIABLE-only 기각 유지. P05 mask가 원인이라는 증명 없음. RTF 미측정, P02 대비 성능 우열 주장 금지.
- Level5 INOTIFY 종료 producer 및 controller relay 47627789493 SUCCESS, WAIT_TERMINAL_JOIN 등록 오류 복구 재발 없음, claim closed, 수동 replay 없음.

## 결정
P05 재시도 예산 1회 소진. 추가 동일 실행 또는 DDS 후보 확대 동결. P02/429 (62.3788%, TO_HOME route mismatch) 범위 한정 진단 기준으로 유지하며 R03 제품/QA 의존성 read-only 감사 준비. P05 런타임 기본 승격 없음. R01 FAIL, R02 성능 검수 HOLD이며 후보 선정 단계만 종결. RTF80/Owner/제품 인수 HOLD. 다음 단계에서도 안전 권한 삭제 금지. 실제 P02 재실행은 새 경량화 후보의 필요 비교에 한정한다. 신규 DDS 수신 장애가 해당 경로에서 발생하면 최초 경계만 좁혀 해결한다.

증거: docs/reports/smartdish/e/performance/evidence/mvp_i3_preparation/rtf80_r01_r02_terminal_review_20261206.json
