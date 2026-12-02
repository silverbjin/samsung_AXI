# QW P2 정지 GUI 관측 부하 분리

- 기준 0fff3aa303e8a74ec6d6155632cf8422a06bd1a1. [Draft PR #94](https://github.com/silverbjin/samsung_AXI/pull/94).
- 고정 적재·센서·월드·물리에서 (1) 계측 유무, (2) pose transport 관측 유무에 대해 각각 BAAB. 두 비교는 서로 다른 변수이며 ECM/접촉 증거는 모든 실행에 남긴다. 첫 비교가 drift 또는 실질 계측 효과를 보이면 두 번째 결과의 귀속은 HOLD다.
- 시작 PIN, no-motion 진단, 기존 delegated-d.lock, 원본 보존·각 arm checkpoint. CPU/wait 자료는 스케줄링 분류이며 solver 함수 실행 시간은 아니다. 제품 설정 및 종료 검수 완화 없음.
- 로컬 P1/P2 단위 13/13 PASS 및 구문 확인. 공통 native CI와 실제 Owner GUI P2: 실행 결과 JOIN 전까지 NOT_RUN. 부품의 WSL2 단위 테스트 3/3 PASS.
- 다음: 이 커밋의 공통 Qualification 종료 검증 → WSL2 GUI, 정확한 ROS/Gazebo 환경 및 owner lock 확인 → 기존 SentinelX에 P2 고정 PIN 1회 실행 → 독립 원본 검수.
