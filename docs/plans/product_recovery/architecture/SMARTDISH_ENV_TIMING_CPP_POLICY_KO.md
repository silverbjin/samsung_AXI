# SmartDish 환경별 Timing 및 C++ 최적화 정책 v1.0
Owner 추가 지침 2026-12-01 14:28 KST. 이전 계약의 일률적인 wall-time 완화 금지를 아래 범위에서 수정한다. 실제 hazard, 안전 정지, 데이터 무결성, 독립 B QA 및 명시적 인수는 유지한다.
## 1. 환경별 검수
Linux CI는 timing 기준 환경이며 일반 커널/공유 runner는 hard-real-time 보증이 아니다. Owner WSL2 GUI는 기능/통합 인수 환경이다. CI에서 동일 기능 및 관련 timing predicate의 실제 PASS 증거가 확인된 경우에만 대응되는 WSL2 wall-time 예산을 완화하거나 순수 성능 gate를 진단으로 전환한다. 기능 PIN/모드/환경/실제 CI run/artifact/판정 scope를 영향 카드에 결합한다. CI RED/HOLD, 미계측, 물리 위반 또는 원본 부족을 WSL2 예외로 PASS 처리 금지. RTF, callback scheduling latency, wall-duration은 원본을 기록한다.
|항목|Linux CI|Owner WSL2 후보|근거/제한|
|---|---|---|---|
|A/D navigation wall budget|240s|480s|Run46581266296 실제 3-leg와 B PASS, 이전 Owner loaded 240s timeout; 2배의 유한 예산, 새 PIN 실제 CI 확인 후 Owner 배포|
|E mission wall budget|650s|1600s|3*480s + bounded transfer/AI/transition margin; 실제 시간초과는 여전히 실패|
|startup phase watchdog|45s|90s|환경에 따른 초기화 대기만; 내부 readiness predicate/기한은 변경 안 함|
|outer supervisor|950s|1900s|늘어난 mission budget 포함; cleanup/signal 계약 유지|
|wall-time performance budget/RTF|정량 검수|진단 및 비교|성능 목표 미달 별도 기록; 물리/기능 PASS를 대체하지 않음|
|Scan/Odom freshness, actual pose, CM, exact TF pair, heartbeat, stop continuity|기존 계약|이번 후보에서 유지|실제 최신 안전 입력/정지의 의존성. CI 해당 predicate PASS 및 별도 의미/음성 검수 근거 있을 때 simulation-only 대안 검토; 미수신/unknown/clock epoch/UUID mismatch fail-closed.|
|LOAD/UNLOAD, AI, staff, cancellation, minimum dwell|기존 계약|유지|서비스 및 안전 계약, 단순 performance 지표 아님.|
기존 240/650/45/950을 기본 CI 정책으로 유지. WSL2는 기존 require_owner 검증(실제 kernel/TTY/GUI/consent/source/run) 경로만 사용. 새 수치 선택은 개발자 결정이며 사용자 환경에서 아직 검수되지 않았다. 시간 무한 제거 대신 유한 2배 budget; 기존 fail/abort/cleanup 유지. 후보 release는 full CI와 독립 검수 이전 금지. 실제 Owner L3는 별도 실행/승인.
## 2. C++ 전환
프로파일/실제 원본 측정으로 hot path를 식별하고 C++ 공식 ROS 타입 지원/rclcpp/TF2 사용을 우선한다. Python 제어 orchestration과 저비용 FSM은 유지. Contact projection 이미 3924 rows 95.79% offline CPU 감소 및 readiness-controlled DDS 15.7% 감소, 185851 exact adapter rows, CI15/15 DDS. Native binary/source/ABI/run provenance, all input/fault semantics, exact byte/field/sequence replay 및 actual DDS/physical L2 검수 필수. 기존 Witness의 collision id, full JSONL, fail precedence 포함하지 않는 현재 projection을 Witness에 그대로 적용 금지. 먼저 CI nominal shadow, 이후 동일 candidate OFF/ON과 Owner에서 검수. 다음 병목 후보 Witness Contact/TF, Recorder executor/encoding, Gazebo bridge; 실측 우선.
## 3. 공개 GitHub 이슈 조사
- microsoft/WSL #11790 https://github.com/microsoft/WSL/issues/11790 (clock skew), #40745 https://github.com/microsoft/WSL/issues/40745 (host/guest clock 및 pause 관측): WSL2 timing gate 분리 근거. SmartDish 동일 원인 확정 아님. OS/clock 설정 변경 안 함.
- ros2/rclpy #1025 https://github.com/ros2/rclpy/issues/1025 (take_message/GIL), #1223 https://github.com/ros2/rclpy/issues/1223 (MultiThreadedExecutor high CPU/timer), ros2/rclcpp #1637 https://github.com/ros2/rclcpp/issues/1637 (executor wait overhead): C++ 전환 후에도 scheduling/실제 DDS 측정 필수. 해당 issue 버전/환경과 본 프로젝트 일치 미확정; 임의 upstream patch 적용 금지.
- gazebosim/ros_gz #368 https://github.com/gazebosim/ros_gz/issues/368 (gpu_lidar bridge RTF), gz-sim #2290 https://github.com/gazebosim/gz-sim/issues/2290 (custom sensor update rate): Contact 50Hz 설정과 per-step 관측 불일치 조사 후보, 동일 Contact 구현 버그 증명 아님. sensor rate/physics 변경 금지.
- ros2/geometry2 #832 https://github.com/ros2/geometry2/issues/832 (multi-edge extrapolation diagnostics): TF edge별 원본 stamp/arrival 확인; timeout 숫자 조정이나 latest fallback보다 정확 pair 재구성 우선. 해당 issue가 본 실패의 원인이라는 증거는 없음.
## 4. 실행 사이클
원장→원본→가설→최소 변경→replay/L0/L1→필요한 실제 L2→종료/Artifact 독립 검수→교육 md+결과 commit→다음 단위. CI가 실행 중이면 동일 run 재시작 금지. FAIL은 원인과 재현 범위 보존. 사용자의 개입은 실제 Owner GUI 동의/승인/환경 접근이 반드시 필요할 때만 요청. 무료 자원 유지.
