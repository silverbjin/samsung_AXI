# I5 적재 전후 정지 구간과 DDS 수신 비교

## 판정

TO_RETURN의 성능 저하는 주행 전 트레이 지지가 확인된 정지 구간부터 관측됐습니다. 반납점에서는 다음 주행 전에 스텝 시간이 다시 낮아졌습니다. 같은 위치의 전후 비교이므로 주행 경로와 회전만으로 이 차이를 설명하기 어렵습니다. LOAD/UNLOAD에서는 물리 상태와 Contact·Pose 소비가 함께 달라집니다. 단일 실행의 짧은 전환 창으로 DART Solver, 센서 또는 DDS 소비를 직접 귀속할 수 없습니다.

| I3-C/I4 원본의 정지 창 | Sim 구간 | Native RTF | 실제 ms/step |
|---|---:|---:|---:|
| T03 트레이 지지 시작 전 | 75.890–76.890s | 57.27% | 1.746 |
| T03 트레이 지지 시작 후, TO_RETURN 수락 전 | 77.090–78.901s | 36.12% | 2.769 |
| 반납점 TO_RETURN 종료 후, 트레이 지지 유지 | 144.317–147.525s | 39.54% | 2.529 |
| 반납점 트레이 지지 종료 후, TO_HOME 수락 전 | 147.725–148.227s | 54.80% | 1.825 |

물리 ECM 스텝에서 트레이와 식기 사이에 양의 접촉 증거가 처음·마지막에 나타난 시점은 76.990s와 147.625s였습니다. 전환 양쪽 100ms Sim은 제외했습니다. 정지 여부는 원본 Odom의 선속도 <0.03m/s와 각속도 <0.15rad/s로 확인했습니다. 실제 시간은 Native Sim→Real의 선형 보간이며 마지막 비적재 창은 0.502 Sim-s의 탐색적 관측입니다. 목표 경계는 별도 Goal UUID 영수증으로 확인했습니다. [구간·해시·원시 지표](../smartdish/e/performance/evidence/mvp_i3_preparation/i5_payload_transition.json)

## 메시지 부하와 내부 계측의 우선순위

| 공식 주행 창 | Recorder 전체 건수/Wall-s | Contact 건수/Sim-s | Contact CDR MB/Wall-s | Pose 건수/Sim-s |
|---|---:|---:|---:|---:|
| TO_TABLE | 1,312 | 1,000 | 1.051 | 20 |
| TO_RETURN | 1,142 | 2,000 | 1.220 | 80 |
| TO_HOME | 1,270 | 1,000 | 1.018 | 20 |

원본 Recorder의 495,403건, 토픽별 수신 합계, 압축 파일 해시와 압축 해제 후 논리 SHA256을 각각 대조했습니다. Raw Recorder는 구독 관측자입니다. 수신률에서 Gazebo의 발행 전체나 Owner 콜백 대기를 역산할 수 없습니다. LiDAR·Odom의 수신률은 Sim-s당 약 10·50건으로 유지됐습니다. TO_RETURN에서는 전체 수신률이 현실 시간당 낮아졌지만 Contact의 CDR은 약 16% 늘고, Pose는 시뮬레이션 시간당 네 배였습니다. Contact·Pose 소비를 가설로 유지합니다.

TO_RETURN과 TO_TABLE을 대조하면 Owner는 관측 Wall-s당 1.204 대 1.212 CPU-s, Bridge는 0.433 대 0.571, Recorder는 0.368 대 0.424였습니다. 이 프로세스의 현실 시간당 CPU 증가가 먼저 나타났다는 증거는 없습니다. Gazebo Server 주 스레드는 기존 독립 검수에서 1.001→2.168 CPU-ms/step을 관측했습니다. UI 기록은 이벤트 기반이며 전체 실행 CPU 4.55초/Wall 396.93초, 대기 이벤트 0건입니다. 구간별 UI 콜백 비용은 미계측입니다. [I2·I3 교차 검사와 DART 사전검사](2026-12-05_MVP_I5_ARCHIVE_BOTTLENECK_KO.md)

다음 검수는 DART `World::step(bool)`과 내부 `ConstraintSolver::solve()`에서 **포함 시간과 자기 시간을 구분**하는 계측입니다. 같은 위치에서 비적재와 적재 정지 창을 우선 비교할 수 있으므로 통합 주행을 추가할 필요성을 계측 결과로 판단합니다. 움직임·MPPI·장면·센서 설정을 함께 바꾸면 이 전환 비용을 구별할 수 없습니다. Solver가 설명하지 못하는 비용이 남으면 Server 센서/Contact 발행·Observer와 DDS 소비 경계를 단계적으로 확인합니다. 기존 Safety 및 STOP·물리 계약을 유지합니다.

## 추적성

- Source `5bdaa70b2b133dc02ea644912f817b33e6c02169`, Run `20261205T004811Z-306026`, 기존 SentinelX Job `job_4ea230b23e61`. Archive SHA256 `aef4d6eac912e1fa5083b6b97a317ae5d633c7e0111224fe99f08de3b2fb0746`. [기존 Terminal·독립 검수 영수증](../smartdish/e/performance/evidence/mvp_i3_preparation/route_20261205T004811Z-306026_terminal.json)
- 명령은 `python3 scripts/smartdish_mvp_i5_phase_review.py RUN_DIRECTORY TERMINAL_RECEIPT.json`입니다. RUN_DIRECTORY는 기존 Archive와 추출된 `a04_live/`를 포함합니다. Archive의 인덱스와 이번에 읽은 파일의 해시를 독립 대조했습니다.
- 신규 주행, CI, 제품 설정 변경 및 내부 함수 계측은 NOT_RUN입니다. 원본 ECM 종료 오류, 별도 파생 물리 검수 및 공식 인수 HOLD는 기존 판정을 유지합니다. [원본/파생 물리 판정](../issues/2026-12-05_MVP_I3_C_I4_ECM_TAIL_KO.md)
