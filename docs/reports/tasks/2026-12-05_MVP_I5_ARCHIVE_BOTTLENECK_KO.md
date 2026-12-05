# I5 적재 구간 병목의 기존 원본 재검수

- 시작 제품 원장 `9cf3b897e6cf901f268aa520c3cbb04d14f5e3e9`. I2 `20261204T100315Z-306023`과 I3 `20261205T004811Z-306026`의 기존 WSL2 GUI AI OFF 원본을 재사용했습니다. 최종 검수 Job `job_84820ea28db1` exit 0, 9.08초. 관련 [I3 종료 Relay](https://github.com/silverbjin/samsung_AXI/actions/runs/47458299439). 신규 주행 NOT_RUN.
- 재현 명령은 `python3 scripts/smartdish_mvp_i5_archive_review.py --reference I2.tar.gz --reference-sha256 I2_SHA --candidate I3.tar.gz --candidate-sha256 I3_SHA`입니다. 두 원본과 sidecar SHA를 대조한 뒤 11개 입력을 원본 인덱스로 검증합니다. 각 목표 수락·종료·STOP의 식별자와 시각을 확인하고, 동일 경로 진행비율 101개 지점으로 비교합니다. 선택 추출과 해시 거부 테스트 2개 PASS. [분석 영수증](../smartdish/e/performance/evidence/mvp_i3_preparation/i5_i2_i3_archive_bottleneck.json)

| 범위 | I2 Native RTF | I3 Native RTF | 경로 최대 편차 |
|---|---:|---:|---:|
| TO_TABLE | 60.43% | 60.42% | 0.025m |
| TO_RETURN | 35.05% | 35.28% | 0.090m |
| TO_HOME | 61.30% | 58.50% | 0.123m |
| ALL_ACTIVE | 47.45% | 47.53% | — |

양쪽 정규화 Nav2 설정 SHA256, SDF 센서 정의와 적재 ID가 일치합니다. 앞 카메라는 생성 로봇 SDF에 없고, 트레이는 trigger 모드로 두 실행에서 프레임과 트리거가 각각 0건이었습니다. I3 적재 구간은 직진 35.22%, 회전 35.53%, 정지 36.26%였으며, 경로 10등분의 RTF는 33.78~36.10%였습니다. 속도 상태는 원본 Odom에서 선속도 0.03m/s와 각속도 0.15rad/s 기준으로 분류했습니다.

I3 적재 구간은 스텝당 실제 2.835ms, Gazebo Server 주 스레드 CPU 관측량 2.168ms였습니다. 비적재 구간의 서버 주 스레드 CPU 관측량은 1.001·1.068ms/step입니다. 1ms sim step을 80% RTF로 유지할 실제 시간 예산은 1.250ms/step입니다. 이 수치는 Main Thread에서 줄여야 할 실행 비용 규모를 보여주지만 Solver·Contact·센서·Observer의 독립 비용을 직접 측정한 값은 아닙니다. 양쪽 실제 원본에서 이미 동일 경로의 적재 저속이 확인됐으므로 같은 통합 주행을 반복하거나 MPPI 배치를 다시 바꾸는 대신 서버 내부의 비용을 구분합니다.

다음은 `READY_MVP_I5_LOADED_SERVER_PHASE_ATTRIBUTION`입니다. 이전 정지 적재 실험의 편차 HOLD 및 상세 Observer 계측을 재사용하고, Gazebo 물리/접촉과 센서/Observer의 비용을 분리할 계측을 우선 만듭니다. WSL2에 `perf` 실행 파일은 없었습니다. 제품 센서·물리 정밀도·STOP·충돌 감시와 공식 인수 HOLD를 유지합니다. [아카이브 판독 조치](../issues/2026-12-05_MVP_I5_ARCHIVE_MEMBER_LIMIT_KO.md)

후속 계측 사전검사에서 WSL2 DART 6.13.2의 `ConstraintSolver::solve()` 및 Gazebo DART 플러그인 7.9.0의 `World::step(bool)` 호출 재배치(`R_X86_64_JUMP_SLOT`)를 확인했습니다. 플러그인 설치 경로 두 곳의 바이너리 SHA256이 동일합니다. 이 결과는 직접 CPU 계측 위치 선정을 지지합니다. 실제 계측기 적용과 함수별 비용 측정은 NOT_RUN입니다. [사전검사 증거](../smartdish/e/performance/evidence/mvp_i3_preparation/i5_wsl2_dart_probe_preflight.json)
