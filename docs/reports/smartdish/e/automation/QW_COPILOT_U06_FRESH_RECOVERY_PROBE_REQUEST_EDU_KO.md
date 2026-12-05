# U06 — 신규 격리 restart recovery 실증 요청
- WHY: 이전 운송 증거 및 실제 no-op 재생과 구별하여, 새 Local terminal→ACK 이후 자동 발견 및 report seal을 실제 검수. 이전 제품 실행/장애 재현 금지.
- parent 126a8e4309d50cfde2bb22fb0a16737614b935ba. Automation branch opt-in Qualification에 새 recovery module 15 tests 추가. 기존 QW qualification 조건 및 DDS/Tk 검수 유지 (새 source PIN과 독립 event 필요). 이전 제품 qualification 또는 simulation 재실행이 아님.
- B1 읽기 전용 재검수 결과 PR94에 인계: https://github.com/silverbjin/samsung_AXI/pull/94#issuecomment-7366320641. 제품 소스/원장/claim 변경 없음.
- 계획: exact PIN qualification producer→explicit receiver→Local transport-only launcher의 정상 종료 후 별도 scanner 시작. ACK run ID 전달하지 않음, 발견 및 raw hash/receipt/ACK 검증, spool ACKED, MD+PLAN commit, 재처리 no-op. 하나의 새 격리 event; no product motion/AI/paid fallback. 실제 process kill이 아니라 producer 종료 후 별도 process restart, live product L3 아님.
- 현재: REQUESTED, 실제 결과 미확보. activation=false, B1 제품 JOIN/과금/repair scope HOLD 유지.
