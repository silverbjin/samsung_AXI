# U03 — Local Terminal Spool 초기 구현
- WHY: Local 종료 이벤트의 원자적 기록과 재전송 안전성을 확보.
- AS-IS: launcher 직접 terminal JSON 기록. TO-BE: POSIX 전용 독립 spool, 원본 archive/receipt SHA 확인, flock 단일 writer, fsync+rename+directory fsync, PENDING/ACKED/REJECTED.
- 변경: scripts/smartdish_qw_local_spool.py, tests/test_smartdish_qw_local_spool.py; parent e579a5f72855489c4d609b3a189e5247c3cbbf36. 동일 digest NOOP, 충돌 HOLD, ACK는 원본 QA 또는 제품 인수가 아님. 인증된 독립 ACK 확인은 U04에서 필요. 원본 보존.
- 검수: SentinelX Windows Python이 WSL2 Ubuntu-24.04 python3 stdin으로 fixture 전달, WSL 임시 디렉터리에서 python -m unittest discover -s tests -p test_smartdish_qw_local_spool.py -v; 12/12 PASS, 0.38s. raw fixture 및 timeout receipt, restart/ACK/충돌/부분 임시 파일/권한 검사. 실제 제품 checkout 및 원본 변경 없음. Live simulation/AI/CI 0.
- 판정: PARTIAL_COMPONENT_TEST_PASS_INACTIVE. launcher 연동, SIGKILL/누락 terminal 복구, 실제 원본/ACK 인증, Native CI 및 장애 주입 검수 미완료. U02 collector/finalizer 미완료. activation=false, 제품 원장 보존.
- NEXT: U02 collector/finalizer 및 U03 launcher 최소 연결을 계속 구현. U04 live 승인 조건은 U00 참조.
