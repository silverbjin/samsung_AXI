# P3 진단 주행 진입 계약 V2 — 사용자 승인 반영

기존 NO_GOAL 정상 종료 의존성을 제거한다. 기존 Local 실제 준비 상태 143 raw Odom, final dwell 1.32288s, archive 125 indexed files, source/run/hash 검증 및 잔존 없음은 재사용. 알려진 post-readiness Gazebo crash/ECM 마지막 행 RED는 진단 진입 차단 사유가 아니나 제품 종료 FAIL 유지. 신규 장애·준비 실패·원본 변조·잔존·STOP 실패는 차단한다. 제품 정상 종료 요구를 false로 변경하면 거부한다. 읽기 전용 정책 검수는 goal 발행하지 않으며 실제 주행은 별도 runtime 구현/CI 및 동일 세션 safety를 통과해야 한다. 기존 제품 경로/안전/센서 변경 없음. CI 및 Local V2 검증 대기.
