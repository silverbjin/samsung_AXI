# SmartDish MVP 제품 실행 아키텍처 경량화 — G00 설계 감사 및 결정안

기준 PIN: 50c5ecffd304e5489740e34240a1e122d65dd48f
신규 브랜치: feat/smartdish-mvp-runtime-lightweight
범위: 읽기 전용 실제 소스·원본 감사와 설계 결정안. 실행 소스 수정, 신규 주행, 기존 인수 변경 없음.

## 1. 목적과 독립 계약
RTF80 목표를 위한 구조적 경량화. 기존 P3 BAAB formal HOLD, P4 Native route HOLD, ECM 종료 RED, 기존 MPPI PARK를 보존한다. 기존 QW_STAGE_STATE는 그대로 두며 신규 MVP 원장을 독립 관리한다. QA_FULL은 역사적 원본 검수와 안전 계약을 유지한다. MVP_LIGHT는 별도 신규 후보로, 명시적 인수 이전 제품 기본값을 바꾸지 않는다. WSL2 GUI, 실제 동적 접시 3개(각 .22kg, cylinder), 로봇/식당 geometry, 기존 Nav2/속도 제한, LiDAR/IMU/Odom/Clock/TF/AMCL/CM, UUID cancel/STOP/LOAD/UNLOAD identity/신선도와 fail-closed 유지. SentinelX 실제 개발 검수 외부 제한 1200초, 비용 0 정책. 제품·QA의 판정 이름과 evidence schema를 분리하여 미실행 항목을 PASS로 표시하지 않는다.

## 2. 카메라 회귀의 직접 원인
- 2026-12-02 17:22 KST 3ab41464e3cedad6a123deeb3add4b3376a9435f: E generated SDF FRONT_OFF 무조건 적용. R03 사용자 제거 요구, R04 저주파 비교 SUPERSEDED. 링크/geometry 보존.
- 22:15 ad35cd1d22494430448d623f41855f692fcefeff: R08 matched baseline에서 모든 센서 보존으로 변경. smartdish_a04_no_goal.py의 camera_overlay FRONT_OFF 제거, verify_product_sensor_baseline으로 교체. 640x480 해상도 복구와 모든 센서 유지의 조건을 함께 적용하면서 전방 제거 정책도 복원됨. 커밋 보고서가 명시한 직접 변경이며 사용자 의도를 추정하여 비난하지 않는다.
- 22:38 3aae4c64ef6fb6959160a75a86becbedd3a7387c: QW08 phase-aware TRIGGERED를 기존 AI OFF 검수 profile에서만 opt-in. ProductRuntime.arm_verified startup frame 의존을 해당 후보에서만 endpoint/quiet readiness로 변경. AI ON은 미적용.
- R08 BAAB 25ec874b54dd4428dcdc1ea6061be38146a01e3b: 독립 원본 4/4, baseline RTF 45.9386%, trigger 45.7368%, 차이 -0.20181pp, drift .30718pp. DDS 수신 1102/1112 대비 1/1. STOP 4/4. 제품 trigger 활성화 HOLD_DRIFT_OR_EFFECT. native GZ 발행 완전성/최종 B QA 미확인, shutdown RED.
- 12-03 08:43 4b883d2c84c48be67e842d69405de6d416cc632a: P3 validate_scope는 AI OFF와 SMARTDISH_E_QW08_CAMERA_MODE 미설정을 요구(BASELINE_CAMERA); P4 계승. 실제 B1 static/transfer_robot.sdf: 전방 camera 30Hz, tray 5Hz, 둘 다 640x480. QW08 receipt 없음. 신규 A도 같은 baseline 계열.
결론: 구현 미존재가 아니라 진단 baseline과 제품 요구사항의 혼용 및 기능 필요성에 성능 개선 gate를 적용한 문제. RTF가 개선되지 않더라도 요구사항인 한 장 촬영은 기능/안전 검수 후 채택할 수 있다. 기능 채택과 성능 판정 분리. 현재 product source에서 전방 RGB 직접 소비자 확인되지 않았으나 전체 외부 소비자 검증은 G01 필요. legacy /restaurant/rgbd/* bridge는 별도 경로이며 실제 sensor/endpoints 감사 후 미사용 bridge만 제거한다.

## 3. 기능별 결정안
- 전방 RGB: MVP 불필요. generated SDF에서 sensor만 제거, 설치 모델/링크/관성 불변. 실제 활성 토픽/소비자/맵 및 Nav2 local costmap 확인. QA_FULL 원형 유지.
- 트레이 RGB: 적재 후 검사 요청에만 640x480 정확히 1장. startup 실제 frame 필요 조건을 센서/bridge/trigger endpoint readiness로 교체하고 가짜 RGB 금지. AI ON: D CAPTURING의 request/stack/transfer/capture ID, 실제 T03 도착 UUID, LOAD ACK, STOP, nav inactive, fresh stamp > LOAD event, RGB hash/receipt와 C 추론 1회, 기존 staff approval 유지. 실제 capture 경로와 QW08 OFF physical witness를 동일 trigger owner 계약에 통합(중복 trigger 금지); AI OFF 제품은 추론 및 검사 요청 없음, 별도 카메라 검수에서만 1장 허용. TO_TABLE/TO_RETURN/TO_HOME/idle/UNLOAD frame 0을 native GZ 및 DDS 독립 관측에서 검증. AI node/model idle 비용은 별도 측정.
- 적재/반납 Pose: 필수. 실제 LOAD가 동적 물체 생성, entity identity, 상대 위치/높이/속도 3개 샘플 및 1초 dwell을 사용한다. UNLOAD는 동일 ID 및 제거 증명, 도착 STOP 사용. 이 경계 검증은 제거하지 않는다.
- 이동 중 접시 Pose: 현재 Witness.sample의 live fail-closed 및 Safety Shadow의 별도 검증에 사용. 로봇 pose/TF/clearance는 유지. 사용자 MVP 요구에 맞춰 상세 접시별 상대 위치/동기화/기울기 계산을 제품 주행에서 분리하는 후보. 실제 접시가 떨어질 가능성은 남으므로 기존 동적 3개 및 속도/가속/감속/회전 조건의 QA에서 검증, 이동 중 심각한 낙하/비정상 접촉의 최소 fault 경로 필요 여부를 독립 안전 계약으로 평가한다. LOAD/UNLOAD boundary 및 필요한 topic lifecycle 확보; 데이터 미관측을 정상 증거로 표시하지 않는다. 기존 live gate를 단순 삭제하지 않는다.
- Contact: B1 실제 c000 floor 66254/c025 tray 66254, A1 floor 65389/tray 0. 실제 약 1kHz(sim) vs SDF 50Hz. 28개 sensor overlay, bridge, Witness, Safety, Recorder, ECM으로 중복. 물리 solver의 collision/contact는 유지, 정상 support 전체 ROS DDS 전달과 상세 JSONL은 QA_FULL. 후보는 Gazebo측 원래 contact pair를 분류/집계하고 예상외 contact/관측 fault 즉시 전달, freshness/heartbeat/identity 유지. 원본 대비 위험 이벤트 누락/overflow/child exit 검증 전 기존 safety 삭제 금지. 발행률 설정값 원인 귀속은 필요한 범위만. 단순 downsample로 순간 충돌을 놓치는 변경 금지.
- ECM: 매 step Model/Name/Pose 및 Collision/ContactSensorData 순회, 38열 TSV/Pair ID, transport pose 기록. 물리 검증용. QA_FULL 원본 그대로. MVP_LIGHT에서 상세 기록 off 후보, 필요한 최소 fault 관측/RTF는 별도 제공. 기존 reviewer 요구가 사라졌다고 PASS 판정하지 않는다. 동일 경로 및 동일 안전 물리 QA 증거는 별도 취득. 단순 TSV writer 개선은 기존 오프라인 .258s 절감으로 PARK.
- Recorder/Safety Shadow: raw spool/상세 검수 trace는 QA_FULL, 제품에서는 핵심 이벤트 및 장애 원인/STOP/UUID/LOAD/CAPTURE/AI/UNLOAD 증거 유지. 독립 QA에 사용되는 기존 recorder와 startup_ready 계약을 분리하여 건강/신선도 안전을 대체하지 않는다. 실제 fail-closed authority와 additive observer의 경계를 우선 명세.
- Owner Runtime: Graph 초고빈도 조회, 중복 Contact/Pose/QA 처리부터 제거 후보. 기존 Persistent Executor 단독 1.73% 절감/ownership hazard 및 sync_scan .49us/call은 PARK. Gazebo GUI는 유지, 편집 plugin 경량화는 이후 독립 요인.

## 4. 개발 단위 및 검수
G00 감사/결정안 (현재): 소스와 기존 원본, 카메라 이력 확보.
G01 MVP 계약/카메라: 신규 opt-in profile, immutable policy manifest, front off + tray trigger640 기능 우선. ROS/Nav2/bridge 실제 소비자, endpoint/quiet, LOAD/UNLOAD, AI OFF/ON(모델 없는 fixture 우선) 검수. 부정 시험: no LOAD, wrong UUID/ID, moving, stale/hash mismatch, duplicate, timeout. 실제 private 모델 및 사용자 인수는 기존 권한 계약 적용. 기존 QW08 자산 재사용; P3 baseline 수정 금지.
G02 phase-aware pose: 적재/반납만 상세 dish pose; 기존 robot motion guard 유지. 실제 dynamic plate QA의 동일 속도/가속/회전/STOP, 낙하/충돌 fault contract 검증.
G03 contact boundary: 고빈도 정상 support 경로를 native local summary + immediate fault로 분리 후보. 동일 물리, 정상/비정상 pair/short event/loss/overflow/epoch/health 검수.
G04 ECM/Recorder/Shadow/Owner QA 분리: 최소 safety/evidence contract와 QA_FULL 분리, 실제 fault injection/cleanup; 성능 후보마다 scope 명확.
G05 GUI 독립 후보: 기존 화면 및 RTF 표시 유지, 필요 없는 편집 plugin 비교.
G06 동일 환경 AI OFF 실제 전체 경로 A/B, 필요시 반복(기존 P3 formal BAAB 재개 아님). RTF native ALL_ACTIVE/TO_RETURN 및 모든 window, 실제 경로/시간/안전, CPU/메시지/bytes, 원본 hash, QA_FULL 별도 검수. 목표 80%, 3pp는 성능 후보 선별이지 기능 요구사항의 채택 조건 아님. 단순 성공 주행은 product acceptance 아님.
G07 통합 및 AI ON/Owner 인수, 비용 0 자동화 연결: 기존 자동화 U04~U09 미완료; 새로운 scope/claim/terminal/ACK/실제 후속 실행 검증 필요. 기존 P3/inert 이벤트 사칭 금지. 새 브랜치 활성화 권한은 기존 승인 절차 유지. 1200초 단일 검수 제한, 독립 terminal 결과로 이어가기. 실패 시 원본 보존, 효과 낮은 재시험 반복 금지.

다음: READY_MVP_G01_CAMERA_POLICY_AND_PHASE_CONTRACT. 본 커밋은 설계/감사만 완료. 기능 제거·실제 launch·성능 개선·자동화 인수 미완료.
