# I5 — DART Solver 자식 함수 직접 계측 (2026-12-05)

- PIN 4c2e626ecc28e209b82c17ff9605eb41a64c7004, 실제 SentinelX script_job_07efa1fe675d4e9899c89fd881438c8f, 독립 재검수 script_job_3007403e9e8d408dbdca8ed2c4a5635a.
- I3 원본 archive 및 6개 indexed inputs 검증, 물리 형상과 관절·충돌·질량·마찰 계약 유지. GPU Sensors만 격리 사본에서 제외, ROS/제품 주행 없음. 4 arms × 2000 steps, 후반 1000 평균. Parent-only/child-instrumented 교차 순서는 B_parent/A_child/A_parent/B_child. 정식 BAAB 아님.

| CPU μs/step | A_child | B_child | 증가 |
|---|---:|---:|---:|
| World::step | 116.681 | 554.851 | 438.169 |
| ConstraintSolver::solve | 94.821 | 520.920 | 426.099 |
| updateConstraints | 40.474 | 75.614 | 35.140 |
| buildConstrainedGroups | 2.731 | 16.865 | 14.134 |
| solveConstrainedGroups | 48.578 | 424.592 | 376.015 |
| Solver 잔여 | 3.038 | 3.848 | 0.810 |

Solver 증가의 88.24%는 그룹 풀이의 포함 시간입니다. 각 child 1 call/step, 비중첩, sum(child) <= solver, 8000 rows independently verified. raw/mono step 간격 일치, CPU>wall 0/4000 settled rows. 추가 계측 raw interval 변화 A -0.114%, B -1.510%; 각 1 pair이며 sleep/pacing과 환경 변동을 포함하므로 무오버헤드의 확증 아님. 컴파일의 misleading-indentation 경고는 기존 probe 구조에서 유래하며 format 검증은 통과했습니다.

적재 2 arms 모두 1000/0/0 직접 트레이 접촉 관측 HOLD를 재현. 실제 식기 간 지지 경로는 기존 observer의 접촉 센서 범위 때문에 미관측일 수 있으나 물리 PASS로 승격하지 않음. 새 제품 RTF 미측정, 기존 47.53%, 목표 80%. 다음은 그룹별 constraint count/dimension과 실제 Dantzig/PGS 호출·실패 및 포함 시간의 분리. Solver 교체·물리 단순화 금지. 동일 원본에서 독립 진단만 진행. [증거 JSON](../smartdish/e/performance/evidence/mvp_i3_preparation/i5_dart_child_phase.json).
