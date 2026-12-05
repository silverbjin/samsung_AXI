# I5 DART 직접 함수 계측 및 원본 제품 형상 비용 분석

## 판정

- 실제 Owner WSL2 DART 6.13.2 및 Gazebo DART plugin 7.9.0의 함수 interposition 검증 PASS. 신규 제품 GUI 주행은 NOT_RUN.
- 원본 I3-C/I4 Archive를 SHA256 및 인덱스 6개 입력으로 검증한 후 같은 T03 LOAD 자세, 식당 World, 로봇 형상, 세 동적 식기의 SDF를 재구성한 격리 진단입니다. GPU Sensors system만 진단 사본에서 비활성화하고 원본 물리/관절/충돌/질량/마찰 및 기존 Contact·Pose·ECM 관측기를 유지했습니다. 제품 소스 설정 및 안전 계약은 바꾸지 않았습니다.
- 첫 실행의 메시 URI 실패는 Gazebo exit 0에도 불구하고 trace 0으로 RED입니다. 동일 원래 설치 모델 경로 복원 후 재검수했습니다.
- B1의 세 식기 중 트레이 직접 지지쌍이 첫 식기만 기록(1000/0/0)되어 기존 물리 증거 기준 HOLD. 원본 결과를 변경하지 않고 A1 비적재만 수행했습니다. A2/B2는 정식 비교 조건을 만족할 수 없어 실행하지 않았습니다. 과거 P3 BAAB HOLD와 제품 인수 HOLD를 그대로 유지합니다.

## 직접 계측 결과

| 진단 / CPU μs per step | Empty World | Loaded World | Empty Solver | Loaded Solver |
|---|---:|---:|---:|---:|
| 단순 트레이 ABI 검증 | 0.985 | 45.991 | 0.578 | 38.947 |
| 실제 원본 형상 재구성 | 109.119 | 566.810 | 88.312 | 533.475 |

각 arm 2000 step, 후반 1000 step 평균. 두 원본 형상은 적재와 Observer 출력 경로를 제외하고 XML 정규화 동일, 계측 바이너리 SHA 동일. 독립 재검수에서 시퀀스, thread, Solver 호출 1회/step, monotonic 순서, 중첩 시간, ECM 2000행 및 원본 파일 hash를 재확인했습니다. 원본 형상 World 증가 457.690μs 중 Solver 증가 445.163μs (97.26%). World−Solver 잔여 증가 12.527μs. 이는 Solver 포함 시간의 연관이며 Solver self time이나 전체 제품 RTF 병목의 97%를 의미하지 않습니다. WSL2에서 CPU 시간 평균이 wall 평균보다 조금 크게 측정되어 clock 불확실성을 보존합니다. 단순 fixture process elapsed는 시작/종료 포함이라 오버헤드 판정으로 부적합합니다.

## 다음 실행

DART 실제 ELF에서 updateConstraints/buildConstrainedGroups/solveConstrainedGroups의 JUMP_SLOT을 확인했습니다. 세 함수의 non-overlapping inclusive CPU/wall 측정 및 잔여량 분석, 계측 오버헤드/clock 검증을 먼저 수행합니다. 물리 지지 증거 미충족 원인은 원본 제품 직접 지지 증거와 비교하여 분석하되 기준을 낮추지 않습니다. 새 full-route run은 기존 PIN admission을 우회하지 않으며, 필요할 때만 실행합니다. 제품 RTF 47.53%, 목표 80%, 최종 인수 HOLD. I5 신규 진단의 독립 증거는 직접 JOIN으로 보존하며 Level 5 I3 전용 registry에는 가짜 claim/ACK를 넣지 않습니다. I5 자동 종료 처리 및 재시작 검증은 후속 실증 대상입니다.

## 재현

`source /opt/ros/jazzy/setup.bash` 후 `python3 scripts/smartdish_mvp_i5_dart_fixture.py OUTPUT --steps 2000`, `python3 scripts/smartdish_mvp_i5_dart_archive_geometry.py OUTPUT --steps 2000 --arms A1_empty`. 실제 실행 시 Owner 전용 delegated-d.lock 획득, immutable source pin, 유휴 서버 확인. 신규 I5 물리 실험은 product acceptance 또는 motion authority를 부여하지 않습니다.

[원본 해시·실행 식별자·독립 검수](../smartdish/e/performance/evidence/mvp_i3_preparation/i5_dart_phase_attribution.json)
