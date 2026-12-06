# RTF80 성과 중심 전환 — Physics Step 2ms 실제 Owner 검수

## 판단
R03/R04에서 보류한 소규모 후보의 추가 반복 대신 Step당 연산 횟수 자체를 줄이는 2ms 후보를 선택한다. 제품 1ms 기본 계약 및 기존 RED/HOLD는 변경하지 않는다. R05의 작은 최적화보다 먼저 독립적인 2ms 후보 승인 계약을 구현하고 검수한다. 이번 범위는 실제 Owner의 정지 feasibility 검수이며 제품 주행/인수/RTF80 달성 아님.

## 1. Headless 격리 (기존 Bullet/Dantzig 원본 재사용)
동일 3초 simulated duration, 3000 vs 1500 step, 후반 1.5초 평균. 이전 Bullet probe 바이너리 동일 SHA, 식기 3개 형상·질량·마찰·관성·지지 유지. 1ms 원본 raw SHA 일치. 2ms 실제 ECM dt/iteration 전수 연속 확인. World CPU/sim-sec 208.250→141.322ms (-32.14%), Solver 177.405→120.720ms (-31.95%). 정지 support 150/150 및 75/75, Contact 평균16, exit0. 과거 기준 vs 신규 후보로 동일 시점 A/B 아님.

## 2. 실제 WSL2 GUI + RX Bridge 동일 조건 A/B
Job job_0150d32d3514, 독립 원본 검수 script_job_ebc8babea5f841e8a989c411ccb26a6a. 기존 Bullet archive geometry, 렌더 Sensors 복원, 실제 P02 Bridge 44 GZ_TO_ROS, /cmd_vel 및 tray trigger 제거. 두 arm 16초 simulation, 후반 8초 CPU 비교. GPU D3D12 NVIDIA. 정규화 scene 해시 동일 (dt/출력 경로 제외). 16000/8000 ECM 전수 step 검수, 지지 샘플 800/800, 400/400, Contact 16, Odom stationary. Gazebo teardown -11 양쪽 원본 보존, 완전한 원본이 있어 진단 게이트 제외 정책 적용. Nav2/Owner/Safety/제품 Recorder 미포함.

| 측정 | 1ms | 2ms |
|---|---:|---:|
| World CPU ms/sim-sec | 277.840 | 184.422 |
| Solver CPU ms/sim-sec | 230.767 | 148.976 |
| Native stationary RTF | 98.370% | 100.000% |
| /clock observed Hz | 1000 | 500 |
| /odom observed Hz | 50 | 50 |
| /scan observed Hz | 10 | 10 |
| IMU count (16sim-sec) | 3201 | 3201 |
| floor/tray Contact count each | 16000 | 8000 |

World -33.62%, Solver -35.44%. 실제 CPU/sim-second 비용으로 비교하며 per-step 비용은 증가. Native sample count 76/74는 formal route ≥80 조건 미충족. real_time_factor=1 cap, 전체 RTF 예측 아님. 1ms/2ms 순차 1회, 반복 drift 미측정. IMU timestamp jitter 미측정, 200Hz nominal 5ms와 2ms lattice 비정수 배수 검수 필요. DDS 독립 수신량 감소는 관측했으나 Native Safety Ingress 유실 해결 증거 아님. 정지 샘플은 움직이는 물리 게이트 대체 불가.

## 3. 제품 후보 승인 구현 (다음 단계)
- 1ms 제품 기본 및 이전 reviewer 유지. 2ms는 immutable source/run/claim으로만 허용된 AI OFF opt-in 진단. apply_collision_candidate 세계 SDF와 receipt의 step_ns 일치. 기존 1ms 고정 gate를 전역 완화하지 않음.
- smartdish_b_product_evidence_qa.check_clock, smartdish_mvp_i5_full_owner_review, bullet_owner_review 및 실제 소비 경계의 1ms 고정값을 감사하여 후보 전용 expected_step_ns(2000000)를 sealed receipt에서 전달. raw dt/iteration/clock 전수 일치, 실제 sim span 및 per-sim-sec 기준. 틀린 dt, 결손, run/source mismatch negative test. 형상·질량·마찰·센서/제어/STOP 조건 불변.
- IMU 200Hz 타임스탬프 간격, Odom50Hz, LiDAR10Hz, TF, Nav2 Controller20Hz, MPPI model_dt=.05와 batch1500, camera 640x480 trigger, CM/STOP, DDS freshness. 2ms에서 원래 허용 조건을 만족할 수 없으면 후보 HOLD. 기존 step-specific 검수를 수치만 완화하지 않음.
- 해당 변경 CI/Owner component 후 새 후보 실제 pre-goal gate. 통과해야 3구간 주행. P02 비교는 범위 한정 진단 기준, 동일 경로/물리 계약 재검수. 각 구간 및 ALL_ACTIVE >=80%, DDS·STOP·물리·안전·원본 독립 JOIN. 신규 변경만 검수. 이전 P05/PGS/QA 반복 금지. 제품 승격 및 사용자 인수 전에는 HOLD.

Raw headless docs/reports/smartdish/e/performance/evidence/mvp_i3_preparation/rtf80_step2ms_headless_receipt_20261206.json / GUI docs/reports/smartdish/e/performance/evidence/mvp_i3_preparation/rtf80_step2ms_gui_rx_receipt_20261206.json. 두 원본 SHA는 3dbc7719483e72ff90bec60a544ce274d013cc6cad93155af519742e0b790dbb / 069d6135a7acb4401734e4cf20e2cef8335095ecfc5e0adbfbac28cb81dab9cc. 상세 selection docs/reports/smartdish/e/performance/evidence/mvp_i3_preparation/rtf80_step2ms_feasibility_selection_20261206.json.
