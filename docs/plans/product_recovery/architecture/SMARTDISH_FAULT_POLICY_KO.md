# Fault policy / gate traceability (proposed, no live change)
| Existing predicate / source | input / requirement | class pending split | owner / independent check |
|---|---|---|---|
| E_MOVING_SENSOR_OR_GRAPH, E_BEFORE_GOAL_SENSOR_STALE | CM active, sole cmd_vel, smoother, clock1, Scan<=.8s/Odom<=.3s | safety | A/CM stop; graph/raw DDS B |
| ProductRuntime.preflight/arrival | clock epoch, callback validity, scan/odom/AMCL<=2s, stop, movement>.25m, AMCL<=.8m | safety/function | A lock, B raw odom/AMCL |
| exact UUID terminal and postterminal dwell | action handle and odom threshold .01/.02, contract >=1s (existing runtime1.3s) | safety | A exact cancel, B raw timeline |
| RAW_ROBOT_POSE_STALE, RAW_DISH_POSE_STALE, NONFINITE_RAW_POSE, POSE_EPOCH_REVERSED | current physical pose age<=.5s | required safety observation | A fail-closed; raw original replay |
| CONTACT_UNEXPECTED/UNIDENTIFIED | physical Contacts with real identity | hazard / missing observation | A fail-closed; B contacts/ECM |
| ACTUAL_MOVING_CLEARANCE | world pose/geom/tilt >.05m | safety | A independent current check; B geometry |
| ACTUAL_MOVING_REGISTRATION | exact map/base vs world+nominal, existing REGISTRATION_MARGIN | safety | A current TF registration proof; B original edges |
| ACTUAL_ROBOT_TILT | current q <=.05rad | safety | A; B pose |
| ACTUAL_VELOCITY_LIMIT | odom v<=SPEED+.05,w<=ANGULAR+.10 | safety | A; B odom |
| DISH_RELATIVE_POSE_LIMIT | actual loaded IDs robot/dish aligned, center<=.015m,z<=.02m, tilt<=.035rad, edge<=.27m | safety | A; B relative pose |
| E_PENDING_ROBOT_POSE_STALE, E_POSE_QUEUE_OVERFLOW, E_POSE_PENDING_GAP, E_POSE_QUEUE_SELECTION/ORDER | historical join .5s, capacity32, sim gap250ms | mixed until latest guard equivalence, then evidence-only historical component | currently fail-closed; B strict original evidence FAIL/HOLD |
| ROBOT_POSE_GAP, DISH_POSE_GAP, DISH_POSE_SKEW, POSE_TF_SYNC_GAP, MOVING_POSE_COVERAGE | original continuity/skew<=150ms/sample>=5 | mixed; cannot suppress while safety dependency remains | A and B; per-input safety equivalence before reassignment |
| disk/serialization/archive failure | required original records and integrity | evidence only if separate safety proven; otherwise unknown fail closed | E sticky fail, B intake rejects |
| LOAD/UNLOAD/CAPTURE/AI hard fail, staff timeout | IDs / receipts / actual status | product function | D/A lock, no approval bypass |
| GUI/server exit failure | actual child status | release fail | E process audit |
Unknown/unclassified, expired safety heartbeat, identity mismatch -> fail closed. Even evidence-only failure never PASS. No blanket exception suppression. No deadline/threshold relaxation; contact completeness per-session strict. Existing repeated research scope unchanged. Source Witness.sample/_sample/end/callback and Product Session, common contract §4.


## v2 검수 범위 (계약 수치 변경 없음)
위 predicate는 모두 유지하며 세부 근거를 Impact Card로 추적한다. 변경되지 않고 기존 live guard가 그대로 책임지는 predicate는 dependency/config/실행 경계 동일성과 원 증거 범위가 확인될 때 계승할 수 있다. 새 safety path에 판단/권한이 이전되는 predicate는 이전의 실제 증거만으로 신규 path를 승인하지 않는다. 영향별 필요한 독립 최신 입력/물리 negative/정지 인과를 증명하고 별도 승인 받는다. 계승 여부 미확정 또는 required safety loss는 fail-closed/HOLD. 전체 위험 목록을 이유로 동일 가설의 actual mission을 무한 반복하지 않는다. 추가 물리 연구를 제품 요구 미충족 면제에 사용하지 않는다.

## 2026-12-01 추가 Owner 지침 (기존 일률 금지 조항의 범위 한정 개정)
[환경별 Timing 및 C++ 정책](SMARTDISH_ENV_TIMING_CPP_POLICY_KO.md) 적용. CI 통과 확인된 대응 범위의 WSL2 wall execution budget 완화 및 성능 지표 진단화, C++ hot path 우선, 공개 issue 근거 조사. 기존 물리/증거/안전 의존 계약은 유지; CI RED/HOLD를 우회하지 않는다. 이번 후보의 수치와 실제 인수는 미검수.
