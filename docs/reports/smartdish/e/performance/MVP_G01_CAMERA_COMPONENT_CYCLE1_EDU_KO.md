# MVP G01 Cycle 1 — 카메라 구성 및 검사 요청 계약 컴포넌트

- 기준 HEAD ddda1c6302b152d00df5463b61822df0bf93b5d1, 자동화 기준 9c192b1435deb0896c08d78445d7a1d977140116. 기존 QW 원장 및 P3/P4 HOLD/RED/PARK 불변.
- 원인: QW08 OFF 진단은 LOAD ACK 직후 촬영, 일반 AI OFF 제품 요구와 다름. 기존 PRODUCT_CANDIDATE는 320x280. 두 경로를 그대로 승격하지 않음.
- 신규 MVP_LIGHT_640는 생성 SDF에서 전방 카메라만 제거하고 트레이 640x480 trigger를 추가. 기존 센서·링크·물리 설정 불변. QA_FULL/기존 모드 불변. legacy RGBD bridge는 실제 consumer 감사 전 보존. 불명확한 front bridge는 fail-closed.
- CapturePermit은 QW08의 실제 LOAD journal/Nav UUID/STOP/CM guard를 재사용하고 CAPTURING phase, request/stack/transfer/capture ID, LOAD stamp, fresh frame/packed bytes/hash/timeout 및 중복을 검증. AI OFF 일반 촬영 거부, 별도 OFF 카메라 검수만 허용. 현재 순수 컴포넌트로 publisher/launcher 연결은 미완료이며 AI ON은 실제 private 모델 검수가 아님.
- 확인: MVP HEAD 일치, MVP CI 없음, 자동화 CI 47239296172 success, 기존 QW CI 3건 terminal success, SentinelX Free DESKTOP-EDHHFAG 연결 및 notifications running=0. UNC 지정 경로 lock 파일 조회 출력 없음; 실제 flock 소유권 미확인. 별도 실행 claim/job 발급 없음. 권한 거부된 pipeline 우회하지 않음.
- 전용 public repo 표준 GitHub-hosted CI는 컴포넌트 및 QW02/QW08 회귀만 수행; source/run/attempt 결과 artifact 기록. 실제 ROS/Gazebo, 독립 raw JOIN, 실제 native quiet, 제품 RTF는 미측정. 추가 과금·Copilot 호출·활성화 없음.
- NEXT: CI 원본 JOIN 및 실제 소비자/런처 admission, A authority executor와 D capture request 연결, native GZ/DDS quiet와 negative 검수. G01 전체 HOLD, 제품 인수 false, Owner HOLD.
