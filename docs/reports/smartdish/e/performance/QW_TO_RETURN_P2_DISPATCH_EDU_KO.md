# P2 실제 WSL2 실행 및 재개점

- 기능 PIN 254960ecdc68a4dd5184025c78f657247e562bba; SentinelX job_2ae0a5e35998 접수. 종료·결과 미확정.
- [공통 Qualification](https://github.com/silverbjin/samsung_AXI/actions/runs/46992608718) contract, DDS/Tk, terminal 모두 PASS. 정확한 WSL2 고정 소스 P2 단위 6/6 PASS.
- 독립 검수기: P2 파일 목록·SHA, raw Native/ECM, 동일 정규화 월드, 스레드 샘플 범위·기존 종료 RED를 분리 검수. P1/P2 로컬 단위 합계 15/15 PASS.
- 먼저 위 job 결과를 조회하고, 종료 후 `python3 scripts/smartdish_qw_to_return_p2_review.py <state.json의 상위 폴더> --source 254960ecdc68a4dd5184025c78f657247e562bba`로 원본을 읽기 전용 재검증한다. 예상 범위가 아니면 첫 오류 원인을 분석·수정·재검증하며 중복 자동 실행을 금지한다.
- 기존 제품 640×480·전체 센서·물리·안전 계약 유지. 제품 최종 인수와 main 병합은 HOLD.
