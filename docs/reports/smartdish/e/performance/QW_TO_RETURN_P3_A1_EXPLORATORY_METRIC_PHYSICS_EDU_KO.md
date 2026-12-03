# P3 A1 — 방안 B 실제 원본 탐색 분석 및 방안 A 필요성 판정

## 범위
사용자 지시: 방안 B 수행 후 방안 A 필요성 판단. 기존 정식 reviewer/compare/runtime 미변경. 실제 SentinelX WSL2 고정 분석 PIN 99c9bef2d570305dc4858f7e4e0396256df74033, exit0, 16.06s. 오프라인 archive intake/metric/ECM replay; 시뮬레이션 0, CI 재실행 0, AI repair 0. 원본 tar 132개 내부 hash 검증, SHA 5675781dda31e822427bc244d4ce6a184ab42907710d45106b938954a6531c2a. 정식 reviewer HOLD_P3_QA_OBSERVER_CLOSE와 원래 Claim 유지. 상세 실제 stdout에서 필요한 수치만 선별하여 docs/reports/smartdish/e/performance/evidence/p3_a1_20261203T050341Z-300005/exploratory_metric_physics_summary.json에 기록(전체 stdout 바이트 동일 영수증 아님). 분석기를 다시 실행하면 전체 JSON 생성 가능. 기존 B1 영수증 SHA 104024f8b1f1a09bfa24f1ddcae4584b86b074f017236633caeaf18aa9c5101f 검증 후 비교.

## 실제 수치
| Window | B1 Native RTF | A1 Native RTF | Delta pp | A1 samples |
|---|---:|---:|---:|---:|
| TO_TABLE | 56.058243% | 51.309940% | -4.748303 | 837 |
| TO_RETURN | 32.810403% | 53.417094% | 20.606691 | 1246 |
| TO_HOME | 53.108838% | 53.480900% | 0.372062 | 1108 |
| ALL_ACTIVE | 44.093952% | 53.333436% | 9.239483 | 3373 |
TO_RETURN relative improvement 62.805357512584116%; native real 125.860458670s vs B1 199.522082717s; simulated coverage 67.231s vs 65.464s. Same runtime, 13/13 fingerprint match, actual geometry_match: start 0.00432468481m/end 0.00471903369m, max 0.164927861m, relative length 0.00212497637, matched=true. A1 length 6.957649857m, B1 6.972466183m. Native real/steady 0.999997736236 TO_RETURN. All windows measured.
- Raw STOP PASS; existing route control guard replay 54286/84470/74900 samples; empty waits 310/168 samples. This is not observer identity or whole safety QA PASS.
- Physical verify_ticks(product-mode) pass=true, 3 legs, 173671 steps, positive ground support all steps, no unexpected contacts, min clearance .297124786m. Empty IDs; tray support not applicable. ECM 208331 complete rows, one malformed post-route tail, strict existing derivative rule; raw/derivative hashes in summary. Shutdown RED preserved.
- A1 observer real identity rejects seq4-9, TF child exit1, prior evidence shows 6821 history rows/399001 raw recorder records with no loss. Actual processing workload after seq4 can differ: registration and identity-bound computation missing. Same config fingerprint does NOT establish same dynamic workload. Pair contrast neither isolates physics solver cost nor proves payload causal effect; B1/A1 single pair no repeat drift estimate.

## 결론 및 방안 A 범위
Option A recommended because TO_RETURN +20.606691 pp exceeds 3pp exploratory relevance by wide margin, matched route/config and physical/STOP/control guard evidence. P1/P2 existing HOLD and R08 confounds preserved. Correct only authenticated P3 EMPTY observer mode; product TO_RETURN 3 unique positive IDs unchanged. All nine actual observer events ACK, clean child close, no gate relaxation. Native CI product/loaded/empty negative and positive contracts. Runtime change requires new pin; compare() same SHA unchanged, existing B1 historic retained. Default choose new same-pin BAAB cohort if equivalence cannot be demonstrated economically; do not relabel old receipt. Analyze registration workload separately if needed. No P4/P5 or product merge. This decision does not itself authorize or perform A implementation. Coordinate PR95 actual first-fault repair and single claim. Existing A1 claim held pending resolution; no A2 dispatch. 
