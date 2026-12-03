# U04 — ACK workflow registration debug / reuse
- WHY: 신규 branch-only workflow_dispatch 파일은 read-only GET에서 404. 기존 검증된 relay workflow ID 439064943 active. POST 또는 Local raw fixture 생성 전 발견.
- Fix: 신규 미등록 workflow 제거, 기존 relay에 local_ack read-only job/입력 추가. 기존 inert/qualification receiver 및 과거 3-job artifact 호환; 미래 4-job receiver의 ACK skipped 검증. 제품 branch, 권한 및 인증 변경 없음.
- 변경 PIN parent f0c26054c903685c17cfcccb5248cd6ff4386502. WSL2 11/11 regression PASS 0.26s. 실제 Local transport/ACK 미수행. 활성화=false.
- NEXT: registered relay exact HEAD로 기존 CI mailbox와 Local terminal/spool/isolated receipt → ACK 검수. 기존 QW B1 claim 유지.
