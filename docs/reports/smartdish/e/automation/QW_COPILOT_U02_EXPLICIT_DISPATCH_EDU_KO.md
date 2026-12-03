# U02 — Explicit dispatch 격리 운송 검증 (구현)
- WHY: 기존 PERF explicit dispatch와 create-only claim을 QW 전용으로 검증한다. 기존 제품 terminal을 재실행하지 않고 historical read-only collector만 재사용한다.
- AS-IS: CI collector에 자동 후속 호출 없음. TO-BE: PR95 전용 marker push → verify-probe → 격리 claim ref 생성 → explicit dispatch → read-only receiver. AI/Local/제품 권한 없음.
- 변경: scripts/smartdish_qw_relay_probe.py, tests/test_smartdish_qw_relay_probe.py, .github/workflows/smartdish-qw-terminal-relay.yml; parent 60d13d64581832ba569ef29398b4d318d98922f5. 신규 workflow는 marker push 또는 명시 dispatch만 허용. AI job 없음. claim writer에만 contents/actions write (기존 PERF 패턴); 새 계정 인증/설정 변경 없음. 불확실한 POST 결과는 HOLD, 재전송 금지. receiver는 정확한 SHA/run/attempt/branch/producer jobs 확인.
- 검수: SentinelX WSL2 임시 디렉터리, 12/12 PASS, 0.25s. 실제 Native CI/POST 미실행. 이전 CI 47016284785 L0, L1/L2 성공, publish skipped (기존 CI이며 신규 기능 검수 아님). 공개 저장소 확인. 기존 제품 PR 및 운영 원장 변경 없음.
- 판정: PARTIAL, activation=false. 기존 Qualification finalizer 및 live route 연결은 별도 구현. probe 결과는 live repair/Local round-trip으로 집계 금지.
- NEXT: 별도 marker 커밋을 통한 Native CI 검수, 실제 dispatch 및 artifact 수집. 이후 U03 연결.
