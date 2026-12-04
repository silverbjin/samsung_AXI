# I2 수동 승격 및 I3 준비 — 2026-12-04

Owner 지시: 안전 계약 삭제 및 MPPI 수동 승격. 이번 변경의 범위는 해당 I2 후보 승격에 필요한 매 1ms 양성 트레이 접촉 증거 조건으로 한정한다. 역사적 FAIL, 기존 QA_FULL, 실제 충돌 방지/STOP/속도/센서/UUID 계약은 변경하지 않는다. MPPI1500은 후속 MVP 개발 프로파일의 승인된 후보로 지정한다. 실제 신규 실행 권한이나 최종 인수 PASS는 아니다. 기존 I2 47.4545% 및 raw 증거 보존. I3는 실제 I2 497246 raw spool에서 원본 시각 및 전체 경로 센서/contact CDR 순서별 digest를 산출한다. 이는 offline 입력 검증이지 실제 DDS 무손실 검수가 아니다. 기존 P4 receiver/Reader/SocketPump는 수정하거나 활성화하지 않는다. 다음 작업은 독립 ROS domain에서 실제 혼합 재생 검수 구현 및 테스트이다.
