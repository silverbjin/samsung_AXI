# U01 — 단일 reviewer Scope Registry
- WHY: 외부 모델의 접근 범위와 변경 가능한 경로를 독립 계약으로 제한한다.
- AS-IS: PERF MODES에 QW scope 없음. TO-BE: 별도 registry 및 pure admission, 기존 validator 변경 없음.
- 변경: .github/smartdish/qw_copilot/scope_registry.json, scripts/smartdish_qw_copilot_scope.py, tests/test_smartdish_qw_copilot_scope.py; parent 0372488643ac5cd0c1583c01c8f57715be6b5dd9.
- 계약: PR95 branch만 허용(제품 branch는 이후 승인 필요), repo/workflow/stage/scope/source/claim/ledger HEAD exact 비교, 하나의 reviewer 파일만 등록. 신뢰 claim 및 현재 HEAD는 독립 호출자가 제공해야 하며, 본 함수는 인증·실제 CAS를 수행하지 않는다. reviewer가 판정 로직을 포함하므로 경로 허용은 자동 출고가 아니다. 독립 semantic 검수 및 별도 publish gate 필수. activation=false.
- 검수: SentinelX Windows Python 3 임시 디렉터리, 실제 제품 원본/checkout 변경 없이 위 동일 파일 문자열 실행. python -m unittest discover -s tests -p test_smartdish_qw_copilot_scope.py -v. 0.3s, 17 tests PASS (positive 1, negative 16). CI run 없음, Local 시뮬레이션 없음, AI 호출 0. 기존 PERF/Level5 코드 변경 없음; PERF 회귀 및 Native CI 미실행, L0 전체 PASS 아님.
- 결과: COMPONENT_TEST_PASS_INACTIVE. 증거 원본은 실행 응답; 별도 raw archive 생성 없음. QW 운영 원장 변경 없음.
- NEXT: U02 terminal identity/digest JOIN 및 U03 local spool 비활성 구현. U00 activation blockers 유지.
