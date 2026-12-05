# U03 — QW07 launcher atomic terminal receipt 연결
- WHY: 실제 launcher 종료 전에 start marker를 보존하고 terminal receipt의 torn write 및 누락을 안전하게 처리.
- AS-IS: terminal direct write. TO-BE: atomic start/terminal (기존 legacy terminal schema 유지), immutable duplicate check, orphan 상태 HOLD, independently supplied envelope → spool binding.
- 변경 scripts/smartdish_qw_local_receipt.py, tests/test_smartdish_qw_local_receipt.py, scripts/smartdish_qw07_sentinelx_native.py; parent a0846fe71de3bbf86660d8d957b3b824f4071a53. 기존 launcher GUI, sensor, env, consent, lock 및 cleanup 실행 계약은 변경하지 않음. state.mkdir 이후 start, finally에서 finish만 호출. 없는 terminal을 exit 0으로 합성하지 않음. inspect의 idle 인자는 독립 호출자가 검증해야 하며 motion 권한 없음. P3 운영 실행기 연동은 별도.
- 검수: 실제 WSL2 격리 임시 디렉터리, launcher py_compile, 10/10 신규 테스트 PASS (0.42s). raw fixture 및 atomic spool binding, duplicate, conflict, orphan, missing terminal, wrong PIN. 실제 제품 raw/launcher execution, kill injection, remote ACK 없음. CI 없음; AI 0, Local simulation 0.
- 판정: LAUNCHER_ATOMIC_RECEIPT_COMPONENT_PASS_INACTIVE; activation=false. U03 실증 전체 PASS 아님.
- NEXT: U02 production qualification opt-in finalizer adapter 및 U04 양방향 연결. QW 운영 원장/PR94 변경 없음.
