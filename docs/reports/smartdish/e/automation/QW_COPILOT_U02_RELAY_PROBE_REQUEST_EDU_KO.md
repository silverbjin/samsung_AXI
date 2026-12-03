# U02 — 격리 relay probe 요청
- WHY: 신규 native CI explicit dispatch 운송과 claim 검수. 기존 성공 제품 CI는 재실행하지 않는다.
- WHAT: PR95 전용 단일 marker. 기존 QW 제품 claim, AI, Local, 제품 인수에 대한 권한 없음. activation=false.
- PIN parent: 405da9a15b37c1eb1622e0a3cce2d8aea9518595
- NEXT: exact HEAD의 push producer 및 workflow_dispatch receiver를 독립 확인. 미완료를 PASS로 기록하지 않는다.
