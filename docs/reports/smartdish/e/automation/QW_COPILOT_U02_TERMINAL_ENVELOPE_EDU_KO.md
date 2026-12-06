# U02 — Terminal envelope v1 초기 구현
- WHY: terminal 문자열만으로 AI/Local을 시작하지 않도록 identity와 digest 대조 계약을 구현.
- AS-IS: QW terminal artifact에는 attempt/claim/hash JOIN 없음. TO-BE: 독립 API 수집, ZIP SHA/CRC 검증, durable claim 후 opt-in relay.
- 변경: scripts/smartdish_qw_terminal.py, tests/test_smartdish_qw_terminal.py, parent 1adf3bb2266392d5598c1afb9dcd04ea1359f108. canonical JSON event ID, digest, 동일 이벤트 NOOP, 내용 충돌 HOLD, exact producer/claim/source/attempt/job 및 SHA 비교. product_acceptance=false, dispatch_authorized=false 고정.
- 테스트: SentinelX Windows Python 임시 디렉터리 python -m unittest discover -s tests -p test_smartdish_qw_terminal.py -v, 14/14 PASS, 0.21s. scope fixture는 parent blob에서 조회. CI/Local 시뮬레이션/AI 호출 0, 원본 archive 생성 없음. synthetic bytes만 사용; 실제 API/CRC JOIN 아님.
- 판정: PARTIAL_COMPONENT_TEST_PASS_INACTIVE. trusted metadata는 호출자가 독립 획득해야 하며 현재 collector 및 workflow finalizer/dispatch 미구현, journal 미구현. Native CI 미실행. U02 미완료. 운영 원장 미변경.
- NEXT: 읽기 전용 API collector와 opt-in finalizer 설계/구현, 실제 artifact 검증, U03 spool. 활성화 HOLD 유지.
