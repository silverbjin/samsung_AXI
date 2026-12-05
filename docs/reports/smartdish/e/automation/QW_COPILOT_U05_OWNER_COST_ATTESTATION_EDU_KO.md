# U05 — Owner 비용 확인 수용 및 실제 진입 게이트 분리
- WHY: 사용자 확인을 받은 과금 조건을 반복 요청하지 않고 실제 제품 Claim 및 승인된 장애와 분리한다.
- Owner attestation: 2026-12-03 KST 사용자 Copilot 무과금 및 잔여량 확인. $0 추가 과금 정책 유지, paid fallback 금지. 정확한 잔여 credits 수치 제공 없음; 기존 billing REST 404 및 독립 API 미검증 사실 보존. 소프트 cap은 청구 상한이 아님. 사용자 확인은 비용 조건 증거이며 무조건 AI 호출 승인 아님.
- parent 0356c786f1984ca134e6130b78cf3404cd3bca75; new scripts/smartdish_qw_live_gate.py, tests/test_smartdish_qw_live_gate.py; WSL2 isolated fixtures 8/8 PASS (0.37s). Read-only exact controller and product HEAD, actual plan and policy, stale-head recheck; owner confirmation distinct from claim and repair admission. No runtime or AI permission returned, no credential changes. Product B1 claim remains active in ledger, known schema fault fixed, registry empty.
- NEXT: actual read-only gate snapshot and independent candidate testing path. HOLD_LIVE_REPAIR_SCOPE_AND_PRODUCT_CLAIM. No product PR changes, no model call, no paid fallback.
