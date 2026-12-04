# MVP G01 Cycle 2 — watchdog 즉시 실행에 따른 실제 Runtime 연결 후보
- Parent 34dc03face2410304ddbd07794d8ccb251f5a011. 기존 G01 CI/원본 JOIN 재사용. 기존 자동 재개 작업을 QW에서 MVP G01~G07 및 U04~U09로 전환하고 즉시 실행 경로를 호출(예약/직접 실행, 외부 이벤트 cycle 0).
- 신규 MVP_LIGHT는 명시적인 Native CI 컨테이너 scope에서만 허용. Owner WSL2, P3, 기존 QW08, CI private/synthetic 모델은 이 단계에서 활성화하지 않음. QA_FULL 기본 경로 그대로.
- 실제 generated SDF + bridge overlay와 startup endpoint/quiet를 기존 A04 launch에 연결. ProductRuntime에 별도 readiness 연결, QW08 LOAD 자동 촬영과 분리. 실제 D CAPTURING 및 emission identity를 OwnerMailbox로 대조하여 A executor에서 한 번의 trigger, CaptureStore receipt 및 independent DDS hash 확인 후 기존 capture_result 발행. AI OFF capture result/pending 없음, 프레임 0 검증. 기존 Nav2/UUID/STOP/CM/LOAD/UNLOAD/물리 안전 변경 없음.
- 신규 부정 시험/컴파일 및 CI needs 기반 terminal route. 같은 workflow의 자동 후속 job이지 대화 독립 Level5 자동 재개 1회로 계산하지 않음. 기존 QW08 테스트 중복 import 제거. 실제 Gazebo native 발행, 전체 미션, QA/RTF 미검수.
- 실제 CI 종료 이벤트의 ChatGPT 외부 이벤트 소스 목록 및 main relay 경로는 404; 권한 우회/신규 PAT/유료 호출/병합 없음. SentinelX notifications running=0, flock 소유권 아직 미검증; Local claim 없음. 기존 formal HOLD/RED/PARK 보존.
- NEXT: 새 CI 결과 및 terminal raw JOIN, 실패 최소 수정. 이후 native ROS/Gazebo 실제 CI, independent QA 및 Local admission. 제품/Owner acceptance false/HOLD.
