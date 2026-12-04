# RTF07 SentinelX 위임 개발 검수 계약 (2026-12-02)
사용자의 이번 지시로 기존 GUI/TTY 수동 승인 및 T03 수동 시작 정책을 **개발 검수에 한해** 변경한다. 최종 사용자 인수만 수동.
D 우선, 동일 Gazebo 단일 가상 월드, DESKTOP-EDHHFAG WSL2 Ubuntu 24.04, NVIDIA GUI, AI OFF, T03, 적재 10초 반납 5초. 기존 안전·정지·Nav2·독립 QA·Native RTF 게이트 변경 없음. 실제 로봇/AI ON/직원 승인 권한 없음.
SMARTDISH_E_SENTINELX_DEV_OFF=1은 D 3개 최적화 + passive RViz만 허용. 기존 TTY 승인 문구는 위임된 SentinelX가 정확한 프롬프트에서 1회 입력. UI는 기존 버튼과 DDS transport readiness 사용, 직접 Nav2/velocity publish 금지. 자동 시작 표식, exact source/run, transport ready, 실제 UI 요청을 기록. manual path 기본값 유지, 자동 시작을 수동 시작으로 위조하지 않는다. 최종 인수 HOLD/REVIEW_REQUIRED. 종료 실패 또는 증거 불일치 시 RED; 동일 재시도 금지. 신규 PIN의 검증을 따로 진행한다.
